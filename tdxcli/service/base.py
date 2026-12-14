"""Service 层基类：rawdata 的业务语义翻译与分页编排。

DAO 返回的 rawdata 不做数据加工；tdx 以数据形式返回错误（ErrorId 字段），
这里统一翻译为 TdxBusinessError。股票分页（docs/10 响应含 has_more 等
字段）由 Service 决定是否自动翻页合并。
"""

from ..constants import MAX_STOCK_PAGES
from ..dao.base import Dao
from ..exceptions import TdxBusinessError

_OK_ERROR_IDS = ("0", 0, None)


class BaseService:
    def __init__(self, dao: Dao):
        self.dao = dao

    def call(self, method: str, params: dict) -> object:
        """通用透传：单次调用 + 业务错误检查（不做分页编排）。"""
        return self._checked(self.dao.post(method, params))

    def call_paged(self, method: str, params: dict) -> object:
        """带股票分页聚合的调用。

        docs/10 响应含 has_more / next_stock_page_index（每页默认 100 只）。
        请求侧翻页参数官方未文档化，按对称命名 stock_page_index 传参，并以
        「页码必须前进」为护栏，防止服务端忽略该参数导致死循环。
        """
        return self._checked(self._merge_pages(method, params, self.dao.post(method, params)))

    # ---------------------------------------------------------------- 内部

    def _merge_pages(self, method: str, params: dict, raw: object) -> object:
        if not isinstance(raw, dict) or not raw.get("has_more"):
            return raw
        page_index = raw.get("stock_page_index", 0)
        pages = [raw]
        for _ in range(MAX_STOCK_PAGES - 1):
            nxt = raw.get("next_stock_page_index")
            if not isinstance(nxt, int) or nxt <= page_index:
                break
            page_index = nxt
            raw = self.dao.post(method, {**params, "stock_page_index": page_index})
            if not isinstance(raw, dict):
                break
            pages.append(raw)
            if not raw.get("has_more"):
                break
        return self._merge_stock_pages(pages)

    @staticmethod
    def _merge_stock_pages(pages: list) -> dict:
        """按 docs/10 响应结构合并各页：Value 按股票代码归并，分页元数据取末页。"""
        base = dict(pages[0])
        value = base.get("Value")
        if not isinstance(value, dict):
            return base
        merged = dict(value)
        for page in pages[1:]:
            page_value = page.get("Value")
            if isinstance(page_value, dict):
                merged.update(page_value)
        base["Value"] = merged
        base["has_more"] = False
        base["stock_page_index"] = pages[-1].get("stock_page_index")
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
