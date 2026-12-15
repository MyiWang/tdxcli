"""Controller 命令的公共执行路径：构建 DAO → Service 调用 → View 渲染。

Controller 只做「编排三件套」，业务判断都在 Service；渲染交给 View。
DAO 在取数完成后即关闭（rawdata 已是内存中的 dict/list，与传输层解耦）。
"""

import sys

from ..dao.factory import create_dao
from ..exceptions import ParamError
from ..service.market_service import MarketService
from ..view.render import render


def make_dao(ctx):
    """按全局选项（即席覆盖）构建 DAO。"""
    opts = ctx.obj
    return create_dao(channel=opts.channel, url=opts.url, timeout=opts.timeout)


def emit(ctx, raw: object, title: str = "", fields: list | None = None) -> None:
    """全部命令的统一输出出口：按全局 --format / --output 渲染。"""
    render(raw, ctx.obj.format, title=title, fields=fields,
           output=getattr(ctx.obj, "output", None))


def run_and_render(ctx, method: str, params: dict, paged: bool = True, title: str = "",
                   fields: list | None = None) -> None:
    dao = make_dao(ctx)
    try:
        service = MarketService(dao)
        raw = service.call_paged(method, params) if paged else service.call(method, params)
    finally:
        dao.close()
    emit(ctx, raw, title=title, fields=fields)


def read_codes(source: str) -> list:
    """从文件或 stdin 读证券代码列表，绕开命令行长度限制。

    source 为 "-" 时读 stdin（如 PowerShell: `Get-Content codes.txt | tdxcli ...`），
    否则按文件路径读取。每行一个代码；也容忍一行内逗号/空白分隔；空行与
    # 注释行忽略。返回未校验的原始字符串（格式校验仍由 validators.stock_codes 做）。
    """
    if source == "-":
        lines = sys.stdin.read().splitlines()
    else:
        try:
            with open(source, encoding="utf-8-sig") as f:
                lines = f.read().splitlines()
        except OSError as exc:
            # 文件不存在/无权限属于请求本身不合法：按退出码约定报 exit 2，而不是抛原始 traceback
            raise ParamError(f"无法读取代码列表文件 {source}: {exc.strerror or exc}") from exc
        except UnicodeDecodeError as exc:
            raise ParamError(f"代码列表文件 {source} 不是 UTF-8 编码: {exc}") from exc
    codes: list = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        for token in line.replace("，", ",").replace(",", " ").split():
            token = token.strip()
            if token and not token.startswith("#"):
                codes.append(token)
    return codes


def resolve_codes(codes: list, codes_file: str, what: str = "证券代码") -> list:
    """位置参数与 --codes-file 二选一合并校验。"""
    if codes and codes_file:
        raise ParamError(f"{what} 与 --codes-file 只能提供其一")
    file_codes = read_codes(codes_file) if codes_file else []
    items = codes or file_codes
    if not items:
        raise ParamError(f"{what}不能为空（可传位置参数或 --codes-file/-）")
    from . import validators as V
    return V.stock_codes(items, what)
