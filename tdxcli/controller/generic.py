"""`call` 通用透传命令：任意 tdx method 直调，双通道可用。

这是「全量覆盖 80 个 tq.* 函数」的兜底入口：尚未封装成专用子命令的能力，
都能用 call 直接调用。透传语义 = 恰好一次请求（不做分页编排）。
"""

import json
import sys

import typer

from ..exceptions import ParamError
from . import validators as V
from .common import run_and_render


def call(
    ctx: typer.Context,
    method: str = typer.Argument(..., help="tdx 函数名，如 get_market_data / get_version"),
    param: list[str] = typer.Option(
        [], "--param", "-p",
        help="参数 k=v，可重复；v 会尝试按 JSON 解析（数字/布尔/列表），失败则按字符串",
    ),
    params_json: str = typer.Option(
        "", "--params-json", help='完整参数 JSON 对象，如 \'{"stock_list":["688318.SH"]}\'；传 "-" 从 stdin 读（绕开命令行长度限制）；--param 同名键将覆盖它',
    ),
):
    """把 method + params 透传给当前通道（兜底全部 tq.* 函数）。"""
    V.method(method)
    params: dict = {}
    if params_json:
        raw_json = sys.stdin.read() if params_json == "-" else params_json
        try:
            parsed = json.loads(raw_json)
        except ValueError as exc:
            raise ParamError(f"--params-json 不是合法 JSON: {exc}")
        if not isinstance(parsed, dict):
            raise ParamError("--params-json 必须是 JSON 对象")
        params.update(parsed)
    for item in param or []:
        if "=" not in item:
            raise ParamError(f"--param 需要 k=v 格式: {item!r}")
        name, _, raw_value = item.partition("=")
        params[name.strip()] = _smart_value(raw_value)
    run_and_render(ctx, method.strip(), params, paged=False)


def _smart_value(raw_value: str):
    try:
        return json.loads(raw_value)
    except ValueError:
        return raw_value
