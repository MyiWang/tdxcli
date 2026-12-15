"""finance 子命令组：财务与交易数据（Phase 3）。

字段名为 tdx 系统码（如 FN1、FN193），未封装字段组合可用 `call` 透传兜底。
"""

import typer

from ..exceptions import ParamError
from ..service.finance_service import FinanceService
from . import validators as V
from .common import emit, make_dao, resolve_codes

app = typer.Typer(no_args_is_help=True, help="财务类：专业财务 / 单项财务 / 股票·板块·市场交易数据")


@app.command("query")
def query(
    ctx: typer.Context,
    kind: str = typer.Argument(..., help="数据种类: financial=专业财务 / gp-one=单项财务 / gpjy=股票交易数据 / bkjy=板块交易数据 / scjy=市场交易数据"),
    codes: list[str] = typer.Argument(None, help="证券/板块代码（scjy 不需要）；或用 --codes-file"),
    codes_file: str = typer.Option("", "--codes-file", help="代码列表文件（'-' 读 stdin）"),
    fields: str = typer.Option("", "--fields", help="字段筛选（逗号分隔），所有 kind 都必须显式传（如 FN1,FN4 / SC1,SC2），不传返回空且不报错。字段码字典见仓库 docs/04"),
    start: str = typer.Option("", "--start", help="起始日期 YYYYMMDD"),
    end: str = typer.Option("", "--end", help="结束日期 YYYYMMDD"),
    report_type: str = typer.Option("report_time", "--report-type", help="专业财报期类型（默认 report_time）"),
):
    """查询财务/交易数据（get_financial_data 等，按 kind 分发）。"""
    kind = kind.strip().lower()
    if kind not in FinanceService.KINDS:
        raise ParamError(f"未知数据种类: {kind}，可选: {', '.join(FinanceService.KINDS)}")
    needs_codes = FinanceService.KINDS[kind][1]
    if needs_codes:
        code_list = resolve_codes(list(codes or []), codes_file, "证券/板块代码")
    else:
        code_list = []
    if needs_codes and not code_list:
        raise ParamError(f"{kind} 需要提供代码（scjy 市场交易数据不需要）")
    if not needs_codes and code_list:
        raise ParamError("scjy 市场交易数据不接受代码参数")
    field_list = V.field_list(fields)
    if kind == "scjy" and not field_list:
        raise ParamError("scjy 市场交易数据必须指定 --fields（如 SC1,SC2，字段见 docs/04/06）")

    def _call(service):
        return service.query(
            kind=kind, stock_list=code_list, field_list=field_list,
            start_time=V.date8(start, "--start"), end_time=V.date8(end, "--end"),
            report_type=report_type,
        )

    dao = make_dao(ctx)
    try:
        raw = _call(FinanceService(dao))
    finally:
        dao.close()
    from ..view.render import render  # noqa: F401
    emit(ctx, raw, title=f"财务数据 {kind}", fields=field_list)
