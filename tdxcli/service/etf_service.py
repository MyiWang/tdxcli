"""ETF / 可转债 Service（docs/07）。"""

from .base import BaseService


class EtfService(BaseService):
    def trackzs(self, *, zs_code: str) -> object:
        """跟踪指数的 ETF 信息（get_trackzs_etf_info）。"""
        return self.call("get_trackzs_etf_info", {"zs_code": zs_code})

    def kzz(self, *, stock_code: str = "", field_list: list | None = None) -> object:
        """可转债信息（get_kzz_info；代码留空返回全部）。"""
        return self.call("get_kzz_info", {
            "stock_code": stock_code,
            "field_list": list(field_list or []),
        })
