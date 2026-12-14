"""公式域 Service：单票指标计算的预热编排 + 批量公式/源码/公式管理。

预热引擎承载 docs/08 与 docs/14 的实战纪律：
- 单票 formula_zb/xg/exp 前必须 formula_set_data_info 喂 K 线，count 必须
  ≥ 公式最大参数周期，否则输出前段为 None；
- 递归指标（MACD/KDJ/EMA 等收敛慢）实战建议不低于 250 根。
批量 formula_process_mul_* 无需预热（函数自带 count 语义，见 docs/08/12）。
"""

from ..constants import (
    DIVIDEND_TO_INT,
    FORMULA_KINDS,
    MAX_SCAN_BATCH,
    WARMUP_DEFAULT,
    WARMUP_PARAM_MULTIPLIER,
)
from .base import BaseService


def parse_formula_arg(formula_arg: str) -> list:
    """'12,26,9' → [12, 26, 9]；空串 → []（使用公式默认参数）。"""
    if not formula_arg or not formula_arg.strip():
        return []
    try:
        return [float(p) for p in formula_arg.replace("，", ",").split(",") if p.strip()]
    except ValueError:
        raise ValueError(f"formula_arg 需为纯数字逗号分隔: {formula_arg!r}")


def resolve_warmup(formula_arg: str, warmup: int | None) -> int:
    """预热条数决策：显式指定 > 默认 250；地板 = 最大参数 × 2（覆盖慢收敛递归指标）。"""
    params = parse_formula_arg(formula_arg)
    max_param = max(params) if params else 0
    base = warmup if warmup and warmup > 0 else WARMUP_DEFAULT
    return max(base, int(max_param * WARMUP_PARAM_MULTIPLIER))


class FormulaService(BaseService):
    def indicator(self, *, stock_code: str, formula_name: str, formula_arg: str = "",
                  kind: str = "zb", stock_period: str = "1d",
                  dividend_type: str = "none", warmup: int | None = None,
                  xsflag: int = -1) -> object:
        """单票公式计算：先按预热条数喂数据，再调公式（两步编排）。

        kind: zb 技术指标 / xg 条件选股 / exp 专家系统。
        """
        count = resolve_warmup(formula_arg, warmup)
        dividend = DIVIDEND_TO_INT[dividend_type]
        self.call("formula_set_data_info", {
            "stock_code": stock_code,
            "stock_period": stock_period,
            "count": count,
            "dividend_type": dividend,
        })
        fn = {"zb": "formula_zb", "xg": "formula_xg", "exp": "formula_exp"}.get(kind)
        if fn is None:
            raise ValueError(f"未知公式种类: {kind}")
        params = {"formula_name": formula_name, "formula_arg": formula_arg}
        if kind == "zb":
            params["xsflag"] = xsflag
        return self.call(fn, params)

    def scan(self, *, formula_name: str, formula_arg: str = "", stock_list: list,
             kind: str = "zb", stock_period: str = "1d", start_time: str = "",
             end_time: str = "", count: int | None = None, dividend_type: str = "none",
             return_count: int = 1, return_date: bool = False,
             xsflag: int = -1, batch_size: int = MAX_SCAN_BATCH) -> object:
        """批量公式计算（formula_process_mul_*，无需 set_data_info）。

        - 超过 500 只自动按 batch_size 分批循环调用并合并结果（tdx 单批上限）；
        - 每批内服务端批次分页（has_more_stock_batch）由 call_paged 自动聚合；
        - count=None 时按预热引擎自动决定（默认 250，不低于最大参数×2）——
          批量公式的 count 同样必须覆盖公式最大参数周期，否则输出为 null。
        """
        if count is None:
            count = resolve_warmup(formula_arg, None)
        stock_list = list(stock_list)
        stocks_batches = [stock_list[i:i + batch_size]
                          for i in range(0, len(stock_list), batch_size)] or [[]]
        raws = []
        for chunk in stocks_batches:
            raws.append(self._scan_once(
                formula_name=formula_name, formula_arg=formula_arg, stock_list=chunk,
                kind=kind, stock_period=stock_period, start_time=start_time,
                end_time=end_time, count=count, dividend_type=dividend_type,
                return_count=return_count, return_date=return_date, xsflag=xsflag,
            ))
        if len(raws) == 1:
            return raws[0]
        return self._merge_scan_batches(raws)

    def _scan_once(self, *, formula_name, formula_arg, stock_list, kind,
                   stock_period, start_time, end_time, count, dividend_type,
                   return_count, return_date, xsflag) -> object:
        params = {
            "formula_name": formula_name,
            "formula_arg": formula_arg,
            "return_count": return_count,
            "return_date": return_date,
            "stock_list": list(stock_list),
            "stock_period": stock_period,
            "start_time": start_time,
            "end_time": end_time,
            "count": count,
            "dividend_type": DIVIDEND_TO_INT[dividend_type],
        }
        if kind == "xg":
            fn = "formula_process_mul_xg"
        elif kind == "exp":
            fn = "formula_process_mul_exp"
            params["xsflag"] = xsflag
        elif kind == "zb":
            fn = "formula_process_mul_zb"
            params["xsflag"] = xsflag
        else:
            raise ValueError(f"未知公式种类: {kind}")
        return self.call_paged(fn, params)

    @staticmethod
    def _merge_scan_batches(raws: list) -> dict:
        """合并多个 500 只批次的结果：顶层股票键归并，元数据取首批判。"""
        base: dict = {}
        for i, raw in enumerate(raws):
            if not isinstance(raw, dict):
                continue
            for key, val in raw.items():
                if key in ("ErrorId", "merged_pages", "has_more", "has_more_stock_batch"):
                    if key == "ErrorId" and key not in base:
                        base[key] = val
                    continue
                if key not in base:
                    base[key] = val
        base["merged_pages"] = sum(int(r.get("merged_pages", 1)) for r in raws
                                   if isinstance(r, dict))
        return base

    def run_src(self, *, formula_src: str, stock_list: list, stock_period: str = "1d",
                start_time: str = "", end_time: str = "", count: int = 0,
                return_count: int = 1, return_date: bool = False,
                xsflag: int = -1, dividend_type: str = "none",
                kind: str = "zb") -> object:
        """临时公式源码批量计算（formula_by_src，公式仅本次调用生效）。"""
        return self.call("formula_by_src", {
            "formula_src": formula_src,
            "stock_list": list(stock_list),
            "stock_period": stock_period,
            "start_time": start_time,
            "end_time": end_time,
            "count": count,
            "return_count": return_count,
            "return_date": return_date,
            "xsflag": xsflag,
            "dividend_type": DIVIDEND_TO_INT[dividend_type],
            "formula_type": FORMULA_KINDS[kind],
        })

    def list_formulas(self, *, kind: str = "zb") -> object:
        """系统缺省公式列表（formula_get_all）。"""
        return self.call("formula_get_all", {"formula_type": FORMULA_KINDS[kind]})

    def formula_info(self, *, formula_code: str, kind: str = "zb") -> object:
        """公式详情（formula_get_info，含参数表 Min/Max/Default，可用于预热决策）。"""
        return self.call("formula_get_info", {
            "formula_type": FORMULA_KINDS[kind],
            "formula_code": formula_code,
        })
