"""Service 层基类：rawdata 的业务语义翻译与分页编排。

DAO 返回的 rawdata 不做数据加工；tdx 以数据形式返回错误（ErrorId 字段），
这里统一翻译为 TdxBusinessError。股票分页由 Service 决定是否自动翻页合并：
- kline 类：has_more / next_stock_page_index（docs/10，每页 100 只）
- 批量公式类：has_more_stock_batch / next_stock_batch_index（docs/08/12 实测）
请求侧翻页参数官方未文档化，按对称命名传参，并以「页码必须前进」为护栏。

能力预检（2026-12-16）：call/call_paged 前查 capabilities 注册表，账户档位不足 /
tqcenter 版本过低 / 内测接口只向 stderr 打警告、不阻断调用（stdout 只有数据，
服务端自身错误仍按 TdxBusinessError 路径透传）。
"""

import sys

from .. import capabilities
from .. import config as cfg
from ..constants import MAX_STOCK_PAGES
from ..dao.base import Dao
from ..dao.tqcenter_client import module_version
from ..exceptions import TdxBusinessError

_OK_ERROR_IDS = ("0", 0, None)

# 分页响应中的技术性元数据键（合并股票数据时剔除）
_PAGE_META_KEYS = frozenset({
    "has_more", "next_stock_page_index", "stock_page_index", "stock_page_count",
    "stock_page_size", "stock_total", "KlinePaged", "KlineTotal",
    "StockBatchPaged", "has_more_stock_batch", "next_stock_batch_index",
    "stock_batch_count", "stock_batch_end_index", "stock_batch_start_index",
    "merged_pages",
})

# 翻页请求参数名（官方未文档化，HTTP 网关实测 2026-12-15）：
# - stock_page（K 线）：传页号；
# - stock_batch（快照/公式等批量类）：传偏移量，取上一页响应的 next_stock_batch_index。
#   此前误传 stock_batch_index，网关忽略后重复返回第一页，导致超过 400 只的部分静默丢失。
_PAGE_REQUEST_KEYS = {
    "stock_page": "stock_page_index",
    "stock_batch": "stock_batch_start_index",
}

# _client_version 的「尚未查询」哨兵（None 是合法的查询结果：版本未知）
_UNSET = object()


class BaseService:
    def __init__(self, dao: Dao):
        self.dao = dao
        self._client_version: str | None | object = _UNSET

    def call(self, method: str, params: dict) -> object:
        """通用透传：单次调用 + 业务错误检查（不做分页编排）。"""
        self._preflight(method)
        return self._checked(self.dao.post(method, params))

    def call_paged(self, method: str, params: dict) -> object:
        """带股票/批次分页聚合的调用（自动识别两种分页变体）。"""
        self._preflight(method)
        return self._checked(self._merge_pages(method, params, self.dao.post(method, params)))

    # ---------------------------------------------------------------- 内部

    def _preflight(self, method: str) -> None:
        """能力预检：注册表命中且档位/版本不满足时向 stderr 警告（不阻断）。

        未登记的方法零开销（不读配置、不查版本）。客户端版本每 Service 实例
        至多解析一次（见 _get_client_version）。
        """
        if method not in capabilities.REGISTRY:
            return
        warnings = capabilities.preflight_warnings(
            method,
            tier=capabilities.AccountTier.parse(cfg.get_entry("account_tier").value),
            client_version=self._get_client_version(),
        )
        for text in warnings:
            print(f"[预检] {text}", file=sys.stderr)

    def _get_client_version(self) -> str | None:
        """客户端 tqcenter 版本，两级来源、每 Service 实例至多解析一次：

        1. 通道查询（tqcenter 通道真实查询 get_version；HTTP 通道返回 None）；
        2. 兜底：用配置的 tqcenter.path 直接调 tqcenter 模块的 get_version——
           tqcenter.py 与 HTTP 网关随同一客户端打包发布、版本一致，且该方法可在
           initialize 之前调用，不建会话（见 dao.tqcenter_client.module_version）。
        """
        if self._client_version is _UNSET:
            version = self.dao.client_version()
            if not version:
                version = module_version(cfg.get_entry("tqcenter.path").value)
            self._client_version = version
        return self._client_version  # type: ignore[return-value]

    def _merge_pages(self, method: str, params: dict, raw: object) -> object:
        if not isinstance(raw, dict):
            return raw
        if raw.get("has_more"):
            return self._merge_by_page(method, params, raw, "stock_page",
                                       has_more_key="has_more")
        if raw.get("has_more_stock_batch"):
            return self._merge_by_page(method, params, raw, "stock_batch",
                                       has_more_key="has_more_stock_batch")
        return raw

    def _merge_by_page(self, method: str, params: dict, first: dict,
                       kind: str, has_more_key: str) -> dict:
        next_key = f"next_{kind}_index"
        request_key = _PAGE_REQUEST_KEYS[kind]
        current = first
        page_index = current.get(f"{kind}_index", 0)
        pages = [current]
        for _ in range(MAX_STOCK_PAGES - 1):
            nxt = current.get(next_key)
            if not isinstance(nxt, int) or nxt <= page_index:
                break  # 护栏：服务端忽略翻页参数（页码不前进）时终止
            page_index = nxt
            current = self.dao.post(method, {**params, request_key: page_index})
            if not isinstance(current, dict):
                break
            pages.append(current)
            if not current.get(has_more_key):
                break
        return self._merge_stock_pages(pages)

    @staticmethod
    def _merge_stock_pages(pages: list) -> dict:
        """合并各页数据：Value 按股票代码归并；无 Value 时（批量公式）按顶层股票键归并。"""
        base = dict(pages[0])
        value = base.get("Value")
        if isinstance(value, dict):
            merged = dict(value)
            for page in pages[1:]:
                page_value = page.get("Value")
                if isinstance(page_value, dict):
                    merged.update(page_value)
            base["Value"] = merged
        else:
            merged = {k: v for k, v in base.items() if k not in _PAGE_META_KEYS}
            for page in pages[1:]:
                for key, val in page.items():
                    if key not in _PAGE_META_KEYS and key not in merged:
                        merged[key] = val
            base = {k: v for k, v in base.items() if k in _PAGE_META_KEYS}
            base.update(merged)
        base["has_more"] = False
        base["has_more_stock_batch"] = False
        base["merged_pages"] = len(pages)
        return base

    def _checked(self, raw: object) -> object:
        if isinstance(raw, dict):
            # JSON-RPC 协议错误信封（实测：HTTP 网关对不支持的方法返回
            # {"error": {"code": -32601, "message": "MCP不支持该tqcenter方法名"}}）
            error = raw.get("error")
            if isinstance(error, dict):
                code = error.get("code", "")
                msg = error.get("message", str(error))
                raise TdxBusinessError(
                    f"tdx 返回协议错误 code={code}: {msg}",
                    error_id=str(code),
                    raw=raw,
                )
            error_id = raw.get("ErrorId")
            if error_id not in _OK_ERROR_IDS:
                msg = raw.get("Msg") or raw.get("Message") or str(raw)[:200]
                raise TdxBusinessError(
                    f"tdx 业务错误 ErrorId={error_id}: {msg}",
                    error_id=str(error_id),
                    raw=raw,
                )
        return raw
