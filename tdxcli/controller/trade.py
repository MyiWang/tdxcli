"""trade 子命令组：账户只读查询（Phase 4，docs/09）。

红线：CLI 不提供下单/撤单命令（order_stock / cancel_order_stock 不封装）；
需要时可用 `call` 透传，但请自行承担合规与资金风险。
"""

import typer

from ..service.trade_service import ACCOUNT_TYPES, TradeService
from ..view.render import render  # noqa: F401
from . import validators as V
from .common import emit, make_dao

app = typer.Typer(no_args_is_help=True, help="交易类：资产/委托/持仓/历史成交 只读查询（不含下单）")


def _run(ctx: typer.Context, service_fn, title: str) -> None:
    dao = make_dao(ctx)
    try:
        raw = service_fn(TradeService(dao))
    finally:
        dao.close()
    emit(ctx, raw, title=title)


@app.command("query")
def query(
    ctx: typer.Context,
    kind: str = typer.Argument(..., help="查询种类: asset=资产 / orders=委托 / positions=持仓 / history=历史成交"),
    account: str = typer.Option(..., "--account", "-a", help="资金账号（需先在通达信客户端登录）"),
    account_type: str = typer.Option("STOCK", "--account-type", help=f"账号类型: {'/'.join(ACCOUNT_TYPES)}"),
    code: str = typer.Option("", "--code", help="证券代码过滤（仅 orders/history 支持）"),
    cancelable_only: bool = typer.Option(False, "--cancelable-only", help="仅查可撤委托（仅 orders 支持）"),
):
    """账户只读查询（stock_account → query_stock_* 两步编排）。"""
    kind = kind.strip().lower()
    if kind not in TradeService.KINDS:
        raise V.ParamError(f"未知查询种类: {kind}，可选: {', '.join(TradeService.KINDS)}")
    account = account.strip()
    if not account:
        raise V.ParamError("资金账号不能为空")
    atype = account_type.strip().upper()
    if atype not in ACCOUNT_TYPES:
        raise V.ParamError(f"账号类型不合法: {account_type!r}，可选: {'/'.join(ACCOUNT_TYPES)}")
    stock_code = V.stock_code(code, "--code") if code.strip() else ""

    def _call(service):
        return service.query(
            kind=kind, account=account, account_type=atype,
            stock_code=stock_code, cancelable_only=cancelable_only,
        )

    _run(ctx, _call, title=f"账户查询 {kind}（{account} / {atype}）")
