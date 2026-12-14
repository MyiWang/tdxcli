"""Controller 命令的公共执行路径：构建 DAO → Service 调用 → View 渲染。

Controller 只做「编排三件套」，业务判断都在 Service；渲染交给 View。
DAO 在取数完成后即关闭（rawdata 已是内存中的 dict/list，与传输层解耦）。
"""

from ..dao.factory import create_dao
from ..service.market_service import MarketService
from ..view.render import render


def run_and_render(ctx, method: str, params: dict, paged: bool = True, title: str = "",
                   fields: list | None = None) -> None:
    opts = ctx.obj  # app.RuntimeOptions：全局选项即席覆盖
    dao = create_dao(channel=opts.channel, url=opts.url, timeout=opts.timeout)
    try:
        service = MarketService(dao)
        raw = service.call_paged(method, params) if paged else service.call(method, params)
    finally:
        dao.close()
    render(raw, opts.format, title=title, fields=fields)
