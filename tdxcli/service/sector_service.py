"""板块域 Service：系统分类成份股 / 板块列表 / 板块成份股（docs/05，只读）。

自定义板块写操作（create_sector 等）不在 CLI 范围，可用 call 透传。
"""

from .base import BaseService


class SectorService(BaseService):
    def stock_list(self, *, market: str = "5", list_type: int = 1) -> object:
        """系统分类成份股（get_stock_list；market: 5 所有A股 / 23 沪深300 等）。"""
        return self.call_paged("get_stock_list", {
            "market": market, "list_type": list_type,
        })

    def sector_list(self, *, ds: bool = False, list_type: int = 0) -> object:
        """板块代码列表（get_sector_list A股 / get_sector_list_ds 扩展市场）。"""
        method = "get_sector_list_ds" if ds else "get_sector_list"
        return self.call(method, {"list_type": list_type})

    def members(self, *, block_code: str, block_type: int = 0, list_type: int = 1) -> object:
        """板块成份股（get_stock_list_in_sector）。"""
        return self.call_paged("get_stock_list_in_sector", {
            "block_code": block_code,
            "block_type": block_type,
            "list_type": list_type,
        })
