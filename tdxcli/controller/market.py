"""market 子命令组：行情域命令（Phase 1）。

Controller 只做参数校验与编排；取数编排（分页聚合、ErrorId 翻译）在
Service 层，渲染在 View 层。
"""

import typer

from ..constants import DIVIDEND_TYPES, PERIODS
from . import validators as V
from .common import resolve_codes, run_and_render

app = typer.Typer(no_args_is_help=True, help="行情类：K线 / 快照 / 交易日 / 基本信息")


@app.command("kline")
def kline(
    ctx: typer.Context,
    codes: list[str] = typer.Argument(None, help="证券代码（可多只）；或用 --codes-file"),
    codes_file: str = typer.Option("", "--codes-file", help="代码列表文件（每行一个，# 注释）；'-' 读 stdin，绕开命令行长度限制"),
    period: str = typer.Option("1d", "--period", "-P", help=f"K线周期: {', '.join(PERIODS)}"),
    start: str = typer.Option("", "--start", help="起始日期 YYYYMMDD（空=不限制）"),
    end: str = typer.Option("", "--end", help="结束日期 YYYYMMDD（空=至今）"),
    count: int = typer.Option(-1, "--count", "-c", help="每只证券返回条数；-1=全量（前复权对比需全量）"),
    dividend: str = typer.Option("none", "--dividend", "-d",
                                 help=f"复权类型: {', '.join(DIVIDEND_TYPES)}（front/back 是减法/加法复权，不能直接算收益率，算收益率用 none）"),
    fields: str = typer.Option("", "--fields", help="字段筛选（逗号分隔），如 Date,Open,High,Low,Close,Volume,Amount"),
    fill_data: bool = typer.Option(True, "--fill-data/--no-fill-data", help="多只股票取K线时是否向后填充空缺"),
):
    """获取历史K线（get_market_data）。多股票自动分页聚合，数量不受命令行长度限制。"""
    params = {
        "field_list": V.field_list(fields),
        "stock_list": resolve_codes(list(codes or []), codes_file),
        "period": V.period(period),
        "start_time": V.date8(start, "--start"),
        "end_time": V.date8(end, "--end"),
        "count": V.count(count),
        "dividend_type": V.dividend(dividend),
        "fill_data": fill_data,
    }
    run_and_render(ctx, "get_market_data", params, paged=True, title="K线",
                   fields=params["field_list"])


@app.command("snapshot")
def snapshot(
    ctx: typer.Context,
    codes: list[str] = typer.Argument(None, help="证券代码（可多只）；或用 --codes-file"),
    codes_file: str = typer.Option("", "--codes-file", help="代码列表文件（'-' 读 stdin）"),
    fields: str = typer.Option("", "--fields", help="字段筛选（逗号分隔），空=全部"),
):
    """批量获取实时快照（get_market_snapshot_batch）。"""
    params = {
        "stock_list": resolve_codes(list(codes or []), codes_file),
        "field_list": V.field_list(fields),
    }
    run_and_render(ctx, "get_market_snapshot_batch", params, paged=True, title="实时快照",
                   fields=params["field_list"])


@app.command("trading-dates")
def trading_dates(
    ctx: typer.Context,
    market: str = typer.Option("SH", "--market", "-m", help="市场代码（文档注明 get_trading_dates 暂固定 SH）"),
    start: str = typer.Option("", "--start", help="起始日期 YYYYMMDD"),
    end: str = typer.Option("", "--end", help="结束日期 YYYYMMDD"),
    count: int = typer.Option(-1, "--count", "-c", help="返回最近 count 个交易日；-1=不限制"),
):
    """获取交易日列表（get_trading_dates）。"""
    params = {
        "market": V.market(market),
        "start_time": V.date8(start, "--start"),
        "end_time": V.date8(end, "--end"),
        "count": V.count(count),
    }
    run_and_render(ctx, "get_trading_dates", params, paged=False, title="交易日")


@app.command("stock-info")
def stock_info(
    ctx: typer.Context,
    code: str = typer.Argument(..., help="证券代码（单只；批量可用 call get_stock_info_batch）"),
    fields: str = typer.Option("", "--fields", help="字段筛选（逗号分隔），空=全部"),
):
    """获取证券基本信息（get_stock_info）。"""
    params = {
        "stock_code": V.stock_code(code),
        "field_list": V.field_list(fields),
    }
    run_and_render(ctx, "get_stock_info", params, paged=False, title="证券基本信息",
                   fields=params["field_list"])


@app.command("more-info")
def more_info(
    ctx: typer.Context,
    code: str = typer.Argument(..., help="证券代码（单只；批量可用 call get_more_info_batch）"),
    fields: str = typer.Option("", "--fields", help="字段筛选（逗号分隔），空=全部（130+ 字段）"),
):
    """获取证券更多信息（get_more_info）：52周高低/估值/市值/涨跌停/连板/重要日期等。"""
    params = {
        "stock_code": V.stock_code(code),
        "field_list": V.field_list(fields),
    }
    run_and_render(ctx, "get_more_info", params, paged=False, title="证券更多信息",
                   fields=params["field_list"])
