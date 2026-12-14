"""交易域 Service：只读查询（docs/09）。

红线：本 Service 不封装任何下单/撤单能力（order_stock / cancel_order_stock）。
查询前需先 stock_account 获取资金账户句柄（>0 有效），为两步编排。
"""

from ..exceptions import TdxBusinessError
from .base import BaseService

ACCOUNT_TYPES = ("STOCK", "CREDIT", "FUTURE", "OPTION", "HKUS")


class TradeService(BaseService):
    # kind → 查询方法；orders/history 支持按股票过滤
    KINDS = {
        "asset": "query_stock_asset",
        "orders": "query_stock_orders",
        "positions": "query_stock_positions",
        "history": "query_history_trade",
    }

    def query(self, *, kind: str, account: str, account_type: str = "STOCK",
              stock_code: str = "", cancelable_only: bool = False) -> object:
        """账户只读查询：先取账户句柄，再按 kind 查询。"""
        method = self.KINDS[kind]
        account_id = self._account_id(account, account_type)
        params: dict = {"account_id": account_id}
        if kind == "orders":
            params.update(stock_code=stock_code, cancelable_only=cancelable_only)
        elif kind == "history":
            params["stock_code"] = stock_code
        return self.call(method, params)

    def _account_id(self, account: str, account_type: str) -> int:
        """stock_account 返回 int 句柄（>0 有效；tqcenter 模式需先在客户端登录账户）。"""
        res = self.dao.post("stock_account", {
            "account": account, "account_type": account_type,
        })
        if isinstance(res, dict) and res.get("ErrorId") not in ("0", 0, None):
            # 实测 HTTP 通道：未登录时返回 {'Error': '资金账户未登录或不存在。', 'ErrorId': '9'}
            msg = res.get("Error") or res.get("Msg") or str(res)
            raise TdxBusinessError(f"stock_account 失败: {msg}",
                                   error_id=str(res.get("ErrorId")), raw=res)
        try:
            handle = int(res)
        except (TypeError, ValueError):
            raise TdxBusinessError(f"stock_account 返回异常: {res!r}")
        if handle <= 0:
            raise TdxBusinessError(
                f"资金账户句柄无效（{handle}）：请确认账号 {account}（{account_type}）"
                "已在通达信客户端登录"
            )
        return handle
