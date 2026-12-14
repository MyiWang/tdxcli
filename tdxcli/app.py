"""tdxcli 应用组装与入口。

全局选项（即席覆盖，优先级高于环境变量与配置文件）::

    --channel http|tqcenter    数据通道
    --url <url>                HTTP JSON-RPC 地址（局域网 portproxy/隧道场景）
    --timeout <sec>            HTTP 超时秒数
    --format table|json|csv    输出格式

分层：Controller（本包 controller/）→ Service（service/）→ DAO（dao/），
View（view/）仅被 Controller 调用。异常 → 退出码映射见 exceptions.py。
"""

from dataclasses import dataclass
from typing import Optional

import typer

from .constants import CHANNELS, OUTPUT_FORMATS
from .controller import (
    config_cmd,
    etf,
    finance,
    formula,
    market,
    sector,
    trade,
    validators as V,
)
from .controller.generic import call
from .exceptions import TdxcliError

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="通达信 TdxQuant CLI（MVC 分层，HTTP / tqcenter 双通道）",
)


@dataclass
class RuntimeOptions:
    """全局选项解析结果，经 ctx.obj 传给各命令。"""

    channel: Optional[str]
    url: Optional[str]
    timeout: Optional[float]
    format: str
    output: Optional[str] = None


@app.callback()
def _main_callback(
    ctx: typer.Context,
    channel: Optional[str] = typer.Option(None, "--channel", "-C", help=f"即席覆盖通道: {'|'.join(CHANNELS)}"),
    url: Optional[str] = typer.Option(None, "--url", help="即席覆盖 HTTP JSON-RPC 地址"),
    timeout: Optional[float] = typer.Option(None, "--timeout", help="即席覆盖 HTTP 超时（秒）"),
    fmt: str = typer.Option("table", "--format", "-f", help=f"输出格式: {'|'.join(OUTPUT_FORMATS)}"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="输出到文件（格式跟 --format；csv 用 utf-8-sig，Excel 直开不乱码）"),
):
    """通达信 TdxQuant 命令行工具。"""
    if channel is not None:
        V.channel(channel)
    if url is not None:
        V.url(url)
    if timeout is not None:
        V.timeout(timeout)
    V.fmt(fmt)
    ctx.obj = RuntimeOptions(channel=channel, url=url, timeout=timeout,
                             format=fmt, output=output)


app.add_typer(config_cmd.app, name="config")
app.add_typer(market.app, name="market")
app.add_typer(formula.app, name="formula")
app.add_typer(finance.app, name="finance")
app.add_typer(sector.app, name="sector")
app.add_typer(etf.app, name="etf")
app.add_typer(trade.app, name="trade")
app.command(name="call")(call)


def main() -> None:
    """console_scripts 入口：统一把 TdxcliError 映射为退出码。"""
    try:
        app()
    except TdxcliError as exc:
        typer.secho(f"[错误 exit={exc.exit_code}] {exc.message}", fg=typer.colors.RED, err=True)
        raise SystemExit(exc.exit_code)


if __name__ == "__main__":
    main()
