"""行情域 Service：get_market_data / 快照 / 交易日 / 证券基本信息的业务编排。"""

import sys

from .base import BaseService

# 复权 K 线逐只检查的价格字段
_PRICE_FIELDS = ("Open", "High", "Low", "Close")
# ≤0 价格警告里最多逐个列出的股票数
_BAD_PRICE_SHOW = 5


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

    def _check_result(self, method: str, params: dict, raw: object) -> None:
        """K 线与快照是「请求的每只股票都应各有一条记录」的方法，取完按请求清单核对；
        K 线另查复权价格是否穿过 0。两者都只向 stderr 提示。"""
        if method == "get_market_data":
            self.warn_missing_stocks(raw, params.get("stock_list") or [])
            self.warn_nonpositive_prices(raw, params.get("dividend_type") or "none")
        elif method == "get_market_snapshot_batch":
            self.warn_missing_stocks(raw, params.get("stock_list") or [])

    def warn_nonpositive_prices(self, raw: object, dividend_type: str) -> None:
        """复权 K 线里出现 ≤0 的价格时向 stderr 提示（stdout 数据不受影响）。

        tdx 的 front 对现金分红做减法：分红高、历史长的股票前段价格会穿过 0
        （600519.SH 全量实测 6067 根里 3617 根收盘为负），穿过之后涨跌幅没有意义。
        等比复权是乘法，不会把正价格乘成 ≤0——front_ratio 出现 ≤0 即说明本客户端
        把它当 front 处理了（tqcenter 1.3.6 实测如此）。
        """
        if dividend_type == "none":
            return
        bad = []
        for code, prices in _adjusted_prices(raw):
            n_bad, n_all = _count_nonpositive(prices)
            if n_bad:
                bad.append((code, n_bad, n_all))
        if not bad:
            return
        if dividend_type == "front":
            why = "tdx 的前复权对现金分红做减法，分红高、历史长的股票前段价格会穿过 0，之后的涨跌幅没有意义"
        elif dividend_type == "front_ratio":
            why = ("等比复权是乘法，不会把正价格乘成 ≤0，说明本客户端把 front_ratio 当 front 处理了"
                   "（tqcenter 1.3.6 实测如此），同样是减法复权")
        else:
            why = "复权价格不应 ≤0"
        shown = "、".join(f"{code} {n_bad}/{n_all} 个值" for code, n_bad, n_all in bad[:_BAD_PRICE_SHOW])
        more = " 等" if len(bad) > _BAD_PRICE_SHOW else ""
        print(f"[警告] {dividend_type} 复权后有 {len(bad)} 只股票出现 ≤0 的价格（{shown}{more}）：{why}；"
              "算收益率请用 --dividend none，不复权价乘同一根 K 线的 ForwardFactor 就是等比前复权价",
              file=sys.stderr)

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


def _adjusted_prices(raw: object):
    """逐股产出 (代码, 开高低收的全部价格值)，兼容两个通道的 K 线形状。

    http：{"Value": {代码: {字段: [值…]}}}；tqcenter：{字段: DataFrame}。
    DataFrame 文档写 index=股票、columns=时间，tqcenter 1.3.6 实测相反，按列名特征
    自适应（与渲染层同一判据：列名像证券代码则列是股票）。
    """
    if not isinstance(raw, dict):
        return
    value = raw.get("Value")
    if isinstance(value, dict):
        for code, block in value.items():
            if isinstance(block, dict):
                yield code, [x for field in _PRICE_FIELDS
                             for x in (block.get(field) if isinstance(block.get(field), (list, tuple)) else ())]
        return
    frames = {field: raw[field] for field in _PRICE_FIELDS if _is_frame(raw.get(field))}
    if not frames:
        return
    first = next(iter(frames.values()))
    labels = [str(c) for c in first.columns]
    if labels and "." in labels[0] and "-" not in labels[0]:
        for si, code in enumerate(labels):  # 实测方向：行是时间、列是股票
            yield code, [row[si] for field in frames for row in frames[field].values]
    else:
        for si, code in enumerate(str(i) for i in first.index):  # 文档方向：行是股票
            yield code, [x for field in frames for x in frames[field].values[si]]


def _is_frame(obj) -> bool:
    """鸭子类型识别 pandas DataFrame，避免引入 pandas 依赖。"""
    return (not isinstance(obj, (dict, list, tuple, str, int, float, bool, type(None)))
            and hasattr(obj, "values") and hasattr(obj, "columns") and hasattr(obj, "index"))


def _count_nonpositive(values) -> tuple[int, int]:
    """(≤0 的个数, 可转成数字的个数)；NaN、空串、None 不计入分母。"""
    n_bad = n_all = 0
    for x in values:
        try:
            v = float(x)
        except (TypeError, ValueError):
            continue
        if v == v:
            n_all += 1
            n_bad += v <= 0
    return n_bad, n_all
