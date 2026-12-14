"""formula 子命令组：通达信公式计算（Phase 2）。

单票指标计算由 Service 层预热引擎编排（formula_set_data_info → formula_zb/xg/exp）；
批量公式无需预热。公式能力依赖公式引擎，HTTP 网关若未覆盖该方法会返回业务错误，
建议配合 tqcenter 通道使用（tdxcli config set channel tqcenter）。
"""

import typer

from ..constants import DIVIDEND_TYPES, PERIODS
from ..exceptions import ParamError
from ..service.formula_service import FormulaService, resolve_warmup
from ..view.render import render  # noqa: F401
from . import validators as V
from .common import emit, make_dao, resolve_codes

app = typer.Typer(no_args_is_help=True, help="公式类：指标计算 / 批量扫描 / 源码运行 / 公式管理")


def _run(ctx: typer.Context, service_fn, title: str, fields: list | None = None) -> None:
    dao = make_dao(ctx)
    try:
        raw = service_fn(FormulaService(dao))
    finally:
        dao.close()
    emit(ctx, raw, title=title, fields=fields)


@app.command("indicator")
def indicator(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="公式名称，如 MACD / KDJ / RSI"),
    code: str = typer.Argument(..., help="证券代码，如 688318.SH"),
    args: str = typer.Option("", "--args", "-a", help='公式参数（纯数字逗号分隔，如 "12,26,9"；空=公式默认参数）'),
    kind: str = typer.Option("zb", "--kind", "-k", help="公式种类: zb=技术指标 / xg=条件选股 / exp=专家系统"),
    period: str = typer.Option("1d", "--period", "-P", help=f"K线周期: {', '.join(PERIODS)}"),
    dividend: str = typer.Option("none", "--dividend", "-d", help=f"复权: {', '.join(DIVIDEND_TYPES)}"),
    warmup: int = typer.Option(0, "--warmup", help="预热K线条数；0=自动（默认 250，且不低于最大参数×2）"),
    xsflag: int = typer.Option(-1, "--xsflag", help="小数位数: -1=默认精度，0~8 指定"),
):
    """单票公式计算（自动预热：先喂 K 线再算公式，避免结果为 None）。"""
    name = name.strip().upper()
    code = V.stock_code(code)
    formula_arg = V.formula_arg(args)
    kind = V.formula_kind(kind)
    period = V.period(period)
    dividend = V.dividend(dividend)
    xsflag = V.xsflag(xsflag)

    def _call(service):
        return service.indicator(
            stock_code=code, formula_name=name, formula_arg=formula_arg,
            kind=kind, stock_period=period, dividend_type=dividend,
            warmup=warmup or None, xsflag=xsflag,
        )

    effective_warmup = resolve_warmup(formula_arg, warmup or None)
    _run(ctx, _call, title=f"公式 {name}({formula_arg or '默认参数'}) @ {code}（预热 {effective_warmup} 根）")


@app.command("scan")
def scan(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="公式名称（系统缺省公式）"),
    stocks: list[str] = typer.Argument(None, help="证券代码列表（可多只，>500 只自动分批）；或用 --codes-file"),
    codes_file: str = typer.Option("", "--codes-file", help="代码列表文件（'-' 读 stdin，绕开命令行长度限制）"),
    args: str = typer.Option("", "--args", "-a", help="公式参数（纯数字逗号分隔）"),
    kind: str = typer.Option("zb", "--kind", "-k", help="公式种类: zb/xg/exp（xg 只返回命中的股票）"),
    period: str = typer.Option("1d", "--period", "-P", help=f"K线周期: {', '.join(PERIODS)}"),
    start: str = typer.Option("", "--start", help="起始日期 YYYYMMDD"),
    end: str = typer.Option("", "--end", help="结束日期 YYYYMMDD"),
    count: int = typer.Option(None, "--count", "-c", help="K线条数；缺省=按预热引擎自动（默认 250 且不低于最大参数×2）；0=按日期区间，>0=最近 n 条，-1=全量"),
    dividend: str = typer.Option("none", "--dividend", "-d", help=f"复权: {', '.join(DIVIDEND_TYPES)}"),
    return_count: int = typer.Option(1, "--return-count", help="每只证券返回条数；0=全部"),
    return_date: bool = typer.Option(False, "--return-date/--no-return-date", help="是否附带日期"),
    xsflag: int = typer.Option(-1, "--xsflag", help="小数位数: -1=默认精度，0~8 指定"),
):
    """批量公式计算（formula_process_mul_*，无需 set_data_info；>500 只自动分批合并）。"""
    name = name.strip().upper()
    stock_list = resolve_codes(list(stocks or []), codes_file)
    formula_arg = V.formula_arg(args)
    kind = V.formula_kind(kind)
    period = V.period(period)
    start = V.date8(start, "--start")
    end = V.date8(end, "--end")
    dividend = V.dividend(dividend)
    xsflag = V.xsflag(xsflag)

    def _call(service):
        return service.scan(
            formula_name=name, formula_arg=formula_arg, stock_list=stock_list,
            kind=kind, stock_period=period, start_time=start, end_time=end,
            count=count, dividend_type=dividend,
            return_count=return_count, return_date=return_date, xsflag=xsflag,
        )

    _run(ctx, _call, title=f"批量公式 {name}({formula_arg or '默认参数'}) × {len(stock_list)} 只")


@app.command("run-src")
def run_src(
    ctx: typer.Context,
    src: str = typer.Argument(..., help='临时公式源码，如 "UP3:UPNDAY(CLOSE,3);"（多条输出线用 ; 分隔）'),
    stocks: list[str] = typer.Argument(None, help="证券代码列表（>500 只自动分批）；或用 --codes-file"),
    codes_file: str = typer.Option("", "--codes-file", help="代码列表文件（'-' 读 stdin）"),
    kind: str = typer.Option("zb", "--kind", "-k", help="公式类型: zb/xg/exp"),
    period: str = typer.Option("1d", "--period", "-P", help=f"K线周期: {', '.join(PERIODS)}"),
    start: str = typer.Option("", "--start", help="起始日期 YYYYMMDD"),
    end: str = typer.Option("", "--end", help="结束日期 YYYYMMDD"),
    count: int = typer.Option(0, "--count", "-c", help="K线条数：0=按日期区间，>0=最近 n 条，-1=全量"),
    return_count: int = typer.Option(1, "--return-count", help="每只证券返回条数；0=全部"),
    return_date: bool = typer.Option(False, "--return-date/--no-return-date", help="是否附带日期"),
    xsflag: int = typer.Option(-1, "--xsflag", help="小数位数: -1=默认精度，0~8 指定"),
    dividend: str = typer.Option("none", "--dividend", "-d", help=f"复权: {', '.join(DIVIDEND_TYPES)}"),
):
    """运行临时公式源码（formula_by_src，公式仅本次调用生效）。"""
    if not src.strip():
        raise ParamError("公式源码不能为空")
    stock_list = resolve_codes(list(stocks or []), codes_file)
    kind = V.formula_kind(kind)
    period = V.period(period)
    start = V.date8(start, "--start")
    end = V.date8(end, "--end")
    xsflag = V.xsflag(xsflag)
    dividend = V.dividend(dividend)

    def _call(service):
        return service.run_src(
            formula_src=src.strip(), stock_list=stock_list, stock_period=period,
            start_time=start, end_time=end, count=count,
            return_count=return_count, return_date=return_date,
            xsflag=xsflag, dividend_type=dividend, kind=kind,
        )

    _run(ctx, _call, title=f"源码公式 × {len(stock_list)} 只")


@app.command("list")
def list_formulas(
    ctx: typer.Context,
    kind: str = typer.Option("zb", "--kind", "-k", help="公式种类: zb=技术指标 / xg=条件选股 / exp=专家系统"),
):
    """列出系统缺省公式（formula_get_all）。"""
    kind = V.formula_kind(kind)
    _run(ctx, lambda service: service.list_formulas(kind=kind), title="公式列表")


@app.command("info")
def info(
    ctx: typer.Context,
    code: str = typer.Argument(..., help="公式代码，如 MACD"),
    kind: str = typer.Option("zb", "--kind", "-k", help="公式种类: zb/xg/exp"),
):
    """查询公式详情（formula_get_info，含参数表 Min/Max/Default）。"""
    code = code.strip().upper()
    kind = V.formula_kind(kind)
    _run(ctx, lambda service: service.formula_info(formula_code=code, kind=kind),
         title=f"公式详情 {code}")
