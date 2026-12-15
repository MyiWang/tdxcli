"""config 子命令组：通道 / HTTP URL / tqcenter 路径 / 账户档位的持久化配置。

配置写入 ~/.tdxcli/config.json；环境变量可在其上即席覆盖（见 tdxcli/config.py）。
"""

import typer
from rich.console import Console
from rich.table import Table

from .. import config as cfg
from . import validators as V

app = typer.Typer(no_args_is_help=True, help="查看与设置 tdxcli 配置（通道、HTTP URL、tqcenter 路径、账户档位）")
console = Console()


@app.command("show")
def show():
    """显示全部生效配置及来源（default / file / env）。"""
    table = Table(title=f"tdxcli 生效配置（{cfg.config_file()}）")
    table.add_column("key", style="cyan")
    table.add_column("value")
    table.add_column("来源", style="dim")
    for entry in cfg.effective().values():
        table.add_row(entry.key, str(entry.value), entry.source)
    console.print(table)


@app.command("get")
def get(key: str = typer.Argument(..., help=f"配置键: {' | '.join(cfg.KNOWN_KEYS)}")):
    """读取单个配置项的生效值与来源。"""
    entry = cfg.get_entry(V.config_key(key))
    console.print(f"{entry.key} = {entry.value}  [dim]({entry.source})[/dim]")


@app.command("set")
def set_cmd(
    key: str = typer.Argument(..., help=f"配置键: {' | '.join(cfg.KNOWN_KEYS)}"),
    value: str = typer.Argument(..., help="配置值"),
):
    """设置配置项并持久化（写入配置文件，优先级低于环境变量）。"""
    key = V.config_key(key)
    value = _convert(key, value)
    cfg.set_value(key, value)
    console.print(f"已写入 {key} = {value} -> {cfg.config_file()}")


def _convert(key: str, value: str):
    """按键分发到对应校验器，返回规范化后的值。"""
    if key == "channel":
        return V.channel(value)
    if key == "http.url":
        return V.url(value)
    if key == "http.timeout":
        return V.timeout(value)
    if key == "tqcenter.path":
        return V.tqcenter_path(value)
    if key == "account_tier":
        return V.account_tier(value)
    raise ValueError(f"未处理的配置键: {key}")  # 编程错误：KNOWN_KEYS 新增时遗漏
