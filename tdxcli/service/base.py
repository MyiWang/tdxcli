"""Service 层基类：rawdata 的业务语义翻译与分页编排。

DAO 返回的 rawdata 不做数据加工；tdx 以数据形式返回错误（ErrorId 字段），
这里统一翻译为 TdxBusinessError。股票分页由 Service 决定是否自动翻页合并：
- kline 类：has_more / next_stock_page_index（docs/10；每页几只随数据量自适应）
- 批量公式类：has_more_stock_batch / next_stock_batch_index（docs/08/12 实测）
请求侧翻页参数官方未文档化，按对称命名传参，并以「页码必须前进」为护栏。
合并纪律：服务端还有页没取就抛错，不把部分数据当完整结果返回——旧的固定 50 页
上限曾让全量日线的重请求只取回 150 只，has_more 还被改成 false（issue #1）。

能力预检（2026-12-16）：call/call_paged 前查 capabilities 注册表，账户档位不足 /
tqcenter 版本过低 / 内测接口只向 stderr 打警告、不阻断调用（stdout 只有数据，
服务端自身错误仍按 TdxBusinessError 路径透传）。
"""

import sys

from .. import capabilities
from .. import config as cfg
from ..constants import MAX_STOCK_PAGES_FALLBACK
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

# 核对请求清单时最多逐个列出的缺失代码数，再多只报总数（避免刷屏）
_MISSING_SHOW = 20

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
        raw = self._checked(self._merge_pages(method, params, self.dao.post(method, params)))
        self._check_result(method, params, raw)
        return raw

    def _check_result(self, method: str, params: dict, raw: object) -> None:
        """分页聚合之后的结果核对钩子，子类按方法覆写（见 MarketService）。

        只向 stderr 提示、不改 raw：Controller 走 call_paged 取数，核对逻辑放在这里
        才能对所有入口生效，又不必让 Controller 懂业务。
        """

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
        """沿 next_{kind}_index 翻页，直到服务端报告取完，再合并各页。

        两道护栏：合并页数上限（请求了几只股票就最多几页）与「下标必须前进」。
        护栏触发时服务端仍报告有更多数据，说明结果不完整，直接抛错——静默返回
        部分数据比报错更糟。
        """
        next_key = f"next_{kind}_index"
        request_key = _PAGE_REQUEST_KEYS[kind]
        max_pages = self._max_pages(params)
        current = first
        page_index = current.get(f"{kind}_index", 0)
        pages = [current]
        stop = ""
        while current.get(has_more_key):
            nxt = current.get(next_key)
            if not isinstance(nxt, int) or nxt <= page_index:
                # 护栏：服务端忽略翻页参数（下标不前进）时终止，避免死循环；先于页数上限判断，
                # 两者同时触发时报出更具体的原因
                stop = f"{next_key}={nxt!r} 没有越过当前下标 {page_index}"
                break
            if len(pages) >= max_pages:
                stop = f"已到合并页数上限（{max_pages} 页）"
                break
            page_index = nxt
            current = self.dao.post(method, {**params, request_key: page_index})
            if not isinstance(current, dict):
                stop = "后续页返回的不是对象"
                break
            pages.append(current)
        if stop:
            stocks = params.get("stock_list")
            scope = (f"请求 {len(set(stocks))} 只"
                     if isinstance(stocks, (list, tuple)) and stocks else "请求清单未知")
            raise TdxBusinessError(
                f"{method} 的分页数据没有取完，已放弃（不返回部分数据）：{stop}，"
                f"但服务端仍报告有更多数据。已合并 {len(pages)} 页、取回 "
                f"{self._count_stocks(pages)} 只（{scope}）；可缩小股票列表或日期范围后重试"
            )
        return self._merge_stock_pages(pages)

    @staticmethod
    def _max_pages(params: dict) -> int:
        """合并页数上限：请求了几只股票就最多几页。

        翻页下标是股票在请求列表里的位置，每页至少消耗一个位置且必须前进，所以
        N 只股票最多 N 页；网关的每页只数不固定（轻请求 100 只、重请求实测 3 只），
        固定页数上限必然在重请求上截断。请求里没有股票列表（如 get_stock_list）时
        用固定兜底值。
        """
        stocks = params.get("stock_list")
        if isinstance(stocks, (list, tuple)) and stocks:
            return len(stocks)
        return MAX_STOCK_PAGES_FALLBACK

    @staticmethod
    def _count_stocks(pages: list) -> int:
        """各页合并后的股票数：有 Value 按股票键计，没有则按顶层股票键计（批量公式）。"""
        keys: set = set()
        for page in pages:
            value = page.get("Value") if isinstance(page, dict) else None
            if isinstance(value, dict):
                keys.update(value)
            elif isinstance(page, dict):
                keys.update(k for k in page if k not in _PAGE_META_KEYS and k != "ErrorId")
        return len(keys)

    def warn_missing_stocks(self, raw: object, stock_list: list) -> None:
        """按请求清单核对结果：有股票整个没出现在结果里时向 stderr 提示。

        只给「请求的每只股票都应各有一条记录」的方法用（K 线、快照批量），且只认
        http 通道的 Value 形状；条件选股这类只返回命中股票的方法不能调用它。
        取不到数据的股票不算缺失——K 线里它们仍在 Value 中，块里只有 ErrorId 和
        空的 Value；快照里失败的代码在响应的 Error 字段中另有说明。
        """
        value = raw.get("Value") if isinstance(raw, dict) else None
        if not isinstance(value, dict):
            return
        wanted = list(dict.fromkeys(stock_list))
        missing = [code for code in wanted if code not in value]
        if not missing:
            return
        shown = ", ".join(missing[:_MISSING_SHOW])
        more = f" …（共 {len(missing)} 只）" if len(missing) > _MISSING_SHOW else ""
        print(f"[警告] 请求 {len(wanted)} 只，返回 {len(value)} 只；未返回：{shown}{more}",
              file=sys.stderr)

    @staticmethod
    def _merge_stock_pages(pages: list) -> dict:
        """合并各页数据：Value 按股票代码归并；无 Value 时（批量公式）按顶层股票键归并。

        只在全部页取完后调用（否则 _merge_by_page 已抛错），所以 has_more 如实为
        False。逐股元数据 KlineTotal 一并跨页归并——每页只带本页股票，不归并的话
        合并结果里它只描述第一页。
        """
        base = dict(pages[0])
        value = base.get("Value")
        if isinstance(value, dict):
            merged = dict(value)
            totals = dict(base["KlineTotal"]) if isinstance(base.get("KlineTotal"), dict) else None
            for page in pages[1:]:
                page_value = page.get("Value")
                if isinstance(page_value, dict):
                    merged.update(page_value)
                if totals is not None and isinstance(page.get("KlineTotal"), dict):
                    totals.update(page["KlineTotal"])
            base["Value"] = merged
            if totals is not None:
                base["KlineTotal"] = totals
        else:
            merged = {k: v for k, v in base.items() if k not in _PAGE_META_KEYS}
            for page in pages[1:]:
                for key, val in page.items():
                    if key not in _PAGE_META_KEYS and key not in merged:
                        merged[key] = val
            base = {k: v for k, v in base.items() if k in _PAGE_META_KEYS}
            base.update(merged)
        base["has_more"] = bool(pages[-1].get("has_more"))
        base["has_more_stock_batch"] = bool(pages[-1].get("has_more_stock_batch"))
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
