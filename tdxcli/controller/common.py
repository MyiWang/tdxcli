"""Controller 命令的公共执行路径：构建 DAO → Service 调用 → View 渲染。

Controller 只做「编排三件套」，业务判断都在 Service；渲染交给 View。
DAO 在取数完成后即关闭（rawdata 已是内存中的 dict/list，与传输层解耦）。
"""

from ..dao.factory import create_dao
from ..service.market_service import MarketService
from ..view.render import render


def make_dao(ctx):
    """按全局选项（即席覆盖）构建 DAO。"""
    opts = ctx.obj
    return create_dao(channel=opts.channel, url=opts.url, timeout=opts.timeout)


def run_and_render(ctx, method: str, params: dict, paged: bool = True, title: str = "",
                   fields: list | None = None) -> None:
    dao = make_dao(ctx)
    try:
        service = MarketService(dao)
        raw = service.call_paged(method, params) if paged else service.call(method, params)
    finally:
        dao.close()
    render(raw, ctx.obj.format, title=title, fields=fields)
