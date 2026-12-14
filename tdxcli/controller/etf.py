"""etf 子命令组：ETF 跟踪信息 / 可转债（Phase 3，docs/07）。"""

import typer

from ..service.etf_service import EtfService
from ..view.render import render
from . import validators as V
from .common import make_dao

app = typer.Typer(no_args_is_help=True, help="ETF/可转债类：跟踪指数 ETF 信息 / 可转债信息")


@app.command("trackzs")
def trackzs(
    ctx: typer.Context,
    zs_code: str = typer.Argument(..., help="指数代码，如 000016.SH"),
):
    """跟踪指数的 ETF 信息（get_trackzs_etf_info）。"""
    zs_code = V.stock_code(zs_code, "指数代码")
    dao = make_dao(ctx)
    try:
        raw = EtfService(dao).trackzs(zs_code=zs_code)
    finally:
        dao.close()
    render(raw, ctx.obj.format, title=f"跟踪 {zs_code} 的 ETF")


@app.command("kzz")
def kzz(
    ctx: typer.Context,
    code: str = typer.Argument(..., help="可转债代码，如 113050.SH / 123039.SZ"),
    fields: str = typer.Option("", "--fields", help="字段筛选（逗号分隔，空=全部）"),
):
    """可转债信息（get_kzz_info，代码必填）。"""
    field_list = V.field_list(fields)
    stock_code = V.stock_code(code, "可转债代码")
    dao = make_dao(ctx)
    try:
        raw = EtfService(dao).kzz(stock_code=stock_code, field_list=field_list)
    finally:
        dao.close()
    render(raw, ctx.obj.format, title=f"可转债 {stock_code}", fields=field_list)
