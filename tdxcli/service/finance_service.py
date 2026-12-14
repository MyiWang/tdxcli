"""财务域 Service：专业财务 / 单项财务 / 股票·板块·市场交易数据（docs/04）。"""

from .base import BaseService


class FinanceService(BaseService):
    """按 kind 分发到对应 tdx 方法；字段名（FN1 等）由 tdx 定义，rawdata 透传。"""

    # kind → (方法名, 是否需要 stock_list)
    KINDS = {
        "financial": ("get_financial_data", True),
        "gp-one": ("get_gp_one_data", True),
        "gpjy": ("get_gpjy_value", True),
        "bkjy": ("get_bkjy_value", True),
        "scjy": ("get_scjy_value", False),
    }

    def query(self, *, kind: str, stock_list: list | None = None,
              field_list: list | None = None, start_time: str = "",
              end_time: str = "", report_type: str = "report_time") -> object:
        method, needs_codes = self.KINDS[kind]
        params: dict = {"field_list": list(field_list or [])}
        if needs_codes:
            params["stock_list"] = list(stock_list or [])
        if method in ("get_financial_data", "get_gpjy_value", "get_bkjy_value", "get_scjy_value"):
            params["start_time"] = start_time
            params["end_time"] = end_time
        if method == "get_financial_data":
            params["report_type"] = report_type
        return self.call_paged(method, params)
