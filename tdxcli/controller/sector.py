"""sector 子命令组：分类板块与成份股只读查询（Phase 3，docs/05）。"""

import typer

from ..exceptions import ParamError
from ..service.sector_service import SectorService
from ..view.render import render
from . import validators as V
from .common import make_dao

app = typer.Typer(no_args_is_help=True, help="板块类：分类成份股 / 板块列表 / 板块成份股（只读）")


@app.command("stocks")
def stocks(
    ctx: typer.Context,
    market: str = typer.Option("5", "--market", "-m", help="分类: 5 所有A股 / 6 上证成份 / 23 沪深300 / 27 中证2000 等"),
    list_type: int = typer.Option(1, "--list-type", help="0=仅代码 / 1=代码+名称"),
):
    """系统分类成份股（get_stock_list）。"""
    market = V.digits(market, "--market")

    def _call(service):
        return service.stock_list(market=market, list_type=list_type)

    dao = make_dao(ctx)
    try:
        raw = _call(SectorService(dao))
    finally:
        dao.close()
    render(raw, ctx.obj.format, title=f"分类成份股 market={market}")


@app.command("list")
def list_sectors(
    ctx: typer.Context,
    ds: bool = typer.Option(False, "--ds", help="扩展市场板块（get_sector_list_ds）"),
    list_type: int = typer.Option(0, "--list-type", help="返回数据类型"),
):
    """板块代码列表（get_sector_list / get_sector_list_ds）。"""

    def _call(service):
        return service.sector_list(ds=ds, list_type=list_type)

    dao = make_dao(ctx)
    try:
        raw = _call(SectorService(dao))
    finally:
        dao.close()
    render(raw, ctx.obj.format, title="扩展市场板块列表" if ds else "A股板块列表")


@app.command("members")
def members(
    ctx: typer.Context,
    block_code: str = typer.Argument(..., help="板块代码，如 881355"),
    block_type: int = typer.Option(0, "--block-type", help="板块类型"),
    list_type: int = typer.Option(1, "--list-type", help="0=仅代码 / 1=代码+名称"),
):
    """板块成份股（get_stock_list_in_sector）。"""
    block_code = block_code.strip()
    if not block_code:
        raise ParamError("板块代码不能为空")

    def _call(service):
        return service.members(block_code=block_code, block_type=block_type, list_type=list_type)

    dao = make_dao(ctx)
    try:
        raw = _call(SectorService(dao))
    finally:
        dao.close()
    render(raw, ctx.obj.format, title=f"板块 {block_code} 成份股")
