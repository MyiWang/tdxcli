"""行情域 Service：get_market_data / 快照 / 交易日 / 证券基本信息的业务编排。"""

from .base import BaseService


class MarketService(BaseService):
    def kline(self, *, stock_list: list, period: str = "1d", start_time: str = "",
              end_time: str = "", count: int = -1, dividend_type: str = "none",
              field_list: list | None = None, fill_data: bool = True) -> object:
        """历史K线（get_market_data）。多股票时自动按服务端分页聚合。"""
        params = {
            "field_list": list(field_list or []),
            "stock_list": list(stock_list),
            "period": period,
            "start_time": start_time,
            "end_time": end_time,
            "count": count,
            "dividend_type": dividend_type,
            "fill_data": fill_data,
        }
        return self.call_paged("get_market_data", params)

    def snapshot(self, *, stock_list: list, field_list: list | None = None) -> object:
        """批量实时快照（get_market_snapshot_batch，单只也可用）。"""
        params = {
            "stock_list": list(stock_list),
            "field_list": list(field_list or []),
        }
        return self.call_paged("get_market_snapshot_batch", params)

    def trading_dates(self, *, market: str = "SH", start_time: str = "",
                      end_time: str = "", count: int = -1) -> object:
        """交易日列表（get_trading_dates，文档注明 market 暂固定 SH）。"""
        return self.call("get_trading_dates", {
            "market": market,
            "start_time": start_time,
            "end_time": end_time,
            "count": count,
        })

    def stock_info(self, *, stock_code: str, field_list: list | None = None) -> object:
        """证券基本信息（get_stock_info，单只；批量用 call get_stock_info_batch）。"""
        return self.call("get_stock_info", {
            "stock_code": stock_code,
            "field_list": list(field_list or []),
        })

    def more_info(self, *, stock_code: str, field_list: list | None = None) -> object:
        """证券更多信息（get_more_info，130+ 字段：52周高低/估值/市值/涨跌停/连板/重要日期）。

        get_more_info / get_stock_info 是两个互补的字段集，不是包含关系。
        """
        return self.call("get_more_info", {
            "stock_code": stock_code,
            "field_list": list(field_list or []),
        })
