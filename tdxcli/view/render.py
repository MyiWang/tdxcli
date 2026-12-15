"""View 层：rawdata → table / json / csv 渲染。

JSON 是无损输出（服务端原始数据原样呈现）；table/csv 依赖可识别的数据形状，
识别失败时降级为 JSON 并在 stderr 提示。fields 参数是渲染层字段过滤
（服务端可能忽略 field_list，如 get_market_snapshot_batch 实测）。

tdx 的 Python 通道可能返回 pandas DataFrame（K线宽表），这里用鸭子类型处理，
避免引入 pandas 依赖。
"""

import csv
import json
import sys

from rich.console import Console
from rich.table import Table

from ..exceptions import ParamError

console = Console()

# 宽表/长表形状中的固定前置列名（字段过滤时保留）
_LEADING_COLS = ("code", "idx")


def render(raw: object, fmt: str, title: str = "", fields: list | None = None,
           output: str | None = None) -> None:
    """把 rawdata 渲染到 stdout 或 output 指定的文件。

    - fmt 非法视为程序错误（Controller 已校验）；
    - table 模式下长列表截断展示（JSON/CSV 保持无损）；
    - output 非空时写入文件：csv 用 utf-8-sig（Excel 直开不乱码），其余 utf-8；
      表格落盘时用固定宽度渲染，避免按终端宽度截断列。
    """
    if fmt not in ("json", "csv", "table"):
        raise ParamError(f"未知输出格式: {fmt}，可选: table/json/csv")
    if output:
        try:
            if fmt == "csv":
                f = open(output, "w", encoding="utf-8-sig", newline="")
            else:
                f = open(output, "w", encoding="utf-8", newline="\n")
        except OSError as exc:
            raise ParamError(f"无法打开输出文件 {output}: {exc}")
        with f:
            _write(raw, fmt, f, file_console=Console(file=f, width=300),
                   title=title, fields=fields)
    else:
        _write(raw, fmt, sys.stdout, file_console=console, title=title, fields=fields)


def _write(raw: object, fmt: str, out, file_console: Console,
           title: str, fields: list | None) -> None:
    if fmt == "json":
        _render_json(_jsonable(raw), out)
    elif fmt == "csv":
        _render_csv(raw, fields, out)
    else:
        _render_table(raw, fields, title, out, file_console)


# table 展示时列表单元格最多显示的元素数（超出部分以 …(+n) 标注）
_TABLE_LIST_LIMIT = 8


# ---------------------------------------------------------------- json

def _jsonable(raw: object) -> object:
    """递归把不可 JSON 序列化的对象（如 DataFrame）转为 dict 描述。"""
    if isinstance(raw, dict):
        return {k: _jsonable(v) for k, v in raw.items()}
    if isinstance(raw, (list, tuple)):
        return [_jsonable(v) for v in raw]
    if isinstance(raw, (str, int, float, bool)) or raw is None:
        return raw
    if hasattr(raw, "to_dict") and hasattr(raw, "columns") and hasattr(raw, "index"):
        # pandas DataFrame：orient=split 保留索引/列名/数据三维信息
        return raw.to_dict(orient="split")
    return str(raw)


def _render_json(data: object, out=None) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str), file=out)


# ---------------------------------------------------------------- csv / table

def _render_csv(raw: object, fields: list | None, out=None) -> None:
    tab = _tabular(raw, fields)
    if tab is None:
        _fallback("CSV", raw, out)
        return
    headers, rows = tab
    writer = csv.writer(out or sys.stdout, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        # 标量列表形状的行本身是标量（如交易日字符串），writerow 会逐字符拆开
        cells = row if isinstance(row, (list, tuple)) else [row]
        writer.writerow(["" if v is None else v for v in cells])


def _render_table(raw: object, fields: list | None, title: str,
                  out=None, file_console: Console | None = None) -> None:
    tab = _tabular(raw, fields, list_limit=_TABLE_LIST_LIMIT)
    if tab is None:
        _fallback("表格", raw, out)
        return
    headers, rows = tab
    table = Table(title=title or None, show_lines=False)
    for h in headers:
        table.add_column(str(h))
    for row in rows:
        cells = row if isinstance(row, (list, tuple)) else [row]  # 同上，防逐字符拆列
        table.add_row(*[str("" if v is None else v) for v in cells])
    target = file_console if out is not None and out is not sys.stdout else console
    target.print(table)


def _fallback(what: str, raw: object, out=None) -> None:
    if out is None or out is sys.stdout:
        sys.stdout.flush()
    print(f"[tdxcli] 该数据形状不支持{what}展示，已降级为 JSON 输出", file=sys.stderr)
    _render_json(_jsonable(raw), out)


def _tabular(raw: object, fields: list | None, list_limit: int | None = None):
    """识别 rawdata 的常见形状，返回 (headers, rows)；不认识返回 None。

    形状 0：{field: DataFrame}（tqcenter K线，轴方向自适应）
    形状 1：K线宽表 {"Value": {code: {field: [列数据...]}}}（docs/10 HTTP 样本）
    形状 2：逐股记录 {"Value": 或顶层 {code: {field: 标量或短列表}}}（快照批量样本）
    形状 3：列式字典 {field: [列数据...], "ErrorId": "0"}（交易日 / formula Value 内层样本）
    形状 4：扁平标量字典（get_stock_info / get_market_snapshot 样本；
            HTTP 网关把扁平字典包进 Value 时同样按此形状处理，如 get_more_info）
    形状 5：标量列表
    另：批量公式把股票键与分页元数据混在顶层，剔除技术键后按形状 1/2 识别。
    """
    if isinstance(raw, dict):
        inner = raw.get("Value")
        if isinstance(inner, (list, tuple)):
            # Value 包装的列表形状（HTTP formula_get_all: {"ErrorId":"0","Value":[{...}]}）
            return _tabular(inner, fields, list_limit)
        value = inner if isinstance(inner, dict) else raw
        tab = _df_kline_shape(value, fields)
        if tab is not None:
            return tab
        tab = _kline_shape(value, fields)
        if tab is not None:
            return tab
        tab = _record_shape(value, fields, list_limit=list_limit)
        if tab is not None:
            return tab
        # formula 结果：{"ErrorId":"0","Value":{输出线名: [列数据...]}}（docs/08/06）
        tab = _columnar_shape(value, fields)
        if tab is not None:
            return tab
        tab = _columnar_shape(raw, fields)
        if tab is not None:
            return tab
        # HTTP 网关的两类包装（实测）：
        # - Value 里是扁平字段字典（get_more_info）→ 按 key/value 两列展示，fields 过滤才生效；
        # - 没有 Value 包装、股票键与分页元数据混在顶层（formula_process_mul_* / formula_by_src）
        #   → 剔除技术键后按逐股形状识别。
        if value is not raw and _flat_scalars(value):
            tab = _scalar_dict_shape(value, fields)
            if tab is not None:
                return tab
        if inner is None:
            stripped = {k: v for k, v in raw.items()
                        if k != "ErrorId" and k not in _TECH_KEYS}
            if stripped and len(stripped) != len(raw):
                for shape in (_kline_shape, _record_shape):
                    tab = shape(stripped, fields)
                    if tab is not None:
                        return tab
        return _scalar_dict_shape(raw, fields)
    if isinstance(raw, (list, tuple)):
        # 字典列表（formula_get_all 样本 [{acCode, acName, isSys}, ...]）→ 长表
        if raw and all(isinstance(v, dict) for v in raw):
            headers: list = []
            for item in raw:
                for k in item:
                    if k not in headers:
                        headers.append(k)
            rows = [[_compact(item.get(h), list_limit) for h in headers] for item in raw]
            return headers, rows
        if raw and all(not isinstance(v, (dict, list)) for v in raw):
            return (["value"], list(raw))
    return None


def _df_kline_shape(value: dict, fields: list | None):
    """形状 0：tqcenter Python 通道的 K线 {field: DataFrame}。

    文档描述 index=股票、columns=时间，但 tqcenter 1.3.6 实测相反
    （index=时间、columns=股票），这里按元素特征自适应判断轴方向。
    columns/index 中的时间序列作为 Date 列输出（fields 过滤只作用于数据字段）。
    """
    frames = {k: v for k, v in value.items()
              if k != "ErrorId" and _is_dataframe(v)}
    if not frames or len(frames) != len(value) - (1 if "ErrorId" in value else 0):
        return None
    first = next(iter(frames.values()))
    index = [str(x) for x in first.index]
    columns = [str(x) for x in first.columns]
    wanted = [f for f in (fields or list(frames)) if f in frames] or list(frames)

    if columns and _looks_like_code(columns[0]):
        stocks, dates = columns, index          # 实测方向：index=时间, columns=股票
        def cell(field: str, si: int, di: int):
            return frames[field].values[di][si]
    else:
        stocks, dates = index, columns          # 文档方向：index=股票, columns=时间
        def cell(field: str, si: int, di: int):
            return frames[field].values[si][di]

    headers = ["code", "idx", "Date"] + wanted
    rows = []
    for si, code in enumerate(stocks):
        for di, date in enumerate(dates):
            row = [code, di, date]
            for f in wanted:
                row.append(cell(f, si, di))
            rows.append(row)
    return headers, rows


def _looks_like_code(text: str) -> bool:
    """股票/证券代码特征：带市场后缀点号（如 688318.SH）；时间戳则含 '-'。"""
    return "." in text and "-" not in text


def _is_dataframe(obj) -> bool:
    """鸭子类型识别 pandas DataFrame，避免引入 pandas 依赖。"""
    return (not isinstance(obj, (dict, list, tuple, str, int, float, bool, type(None)))
            and hasattr(obj, "to_dict") and hasattr(obj, "columns") and hasattr(obj, "index"))


def _kline_shape(value: dict, fields: list | None):
    """形状 1：每只股票一个 {field: list} 宽表，各字段列表等长对齐。

    注意 docs/10 样本中每只股票块内还带一个标量 ErrorId，需跳过。
    """
    if not value:
        return None
    codes = list(value.keys())
    collected: list = []
    lengths: dict = {}
    for code in codes:
        block = value[code]
        if not isinstance(block, dict):
            return None
        for f, v in block.items():
            if f == "ErrorId":
                continue
            if not isinstance(v, list):
                return None
            if f not in collected:
                collected.append(f)
        lengths[code] = max((len(v) for f, v in block.items() if f != "ErrorId"), default=0)
    wanted = [f for f in (fields or collected) if f in collected] or collected
    headers = ["code", "idx"] + wanted
    rows = []
    for code in codes:
        block = value[code]
        for i in range(lengths[code]):
            rows.append([code, i] + [_cell(block, f, i) for f in wanted])
    return headers, rows


def _record_shape(value: dict, fields: list | None, list_limit: int | None = None):
    """形状 2：{code: {field: 标量或短列表}}。

    股票数 ≤2 时转置为「字段做行、股票做列」（窄终端友好）；更多时用长表。
    """
    if not value:
        return None
    if not all(isinstance(v, dict) for v in value.values()):
        return None
    collected: list = []
    for block in value.values():
        for f in block:
            if f not in collected:
                collected.append(f)
    if not collected:
        return None
    wanted = [f for f in (fields or collected) if f in collected] or collected
    codes = list(value.keys())
    if len(codes) <= 2:
        headers = ["field"] + codes
        rows = [[f] + [_compact(value[c].get(f), list_limit) for c in codes] for f in wanted]
    else:
        headers = ["code"] + wanted
        rows = [[c] + [_compact(value[c].get(f), list_limit) for f in wanted] for c in codes]
    return headers, rows


def _columnar_shape(raw: dict, fields: list | None):
    """形状 3：{field: [列数据...]}（忽略 ErrorId 等标量键），列转行。"""
    columns = {k: v for k, v in raw.items()
               if k != "ErrorId" and isinstance(v, (list, tuple))}
    if not columns or len(columns) != len(raw) - (1 if "ErrorId" in raw else 0):
        return None
    wanted = [f for f in (fields or list(columns)) if f in columns] or list(columns)
    length = max((len(v) for v in columns.values()), default=0)
    rows = [[_cell(columns, f, i) for f in wanted] for i in range(length)]
    return wanted, rows


def _flat_scalars(value: dict) -> bool:
    """扁平字段字典：值都是标量或标量列表。

    排除 formula_get_info 这类混合结构（Para/Line 是字典列表），它们保持降级 JSON。
    """
    return bool(value) and all(
        not isinstance(v, dict)
        and not (isinstance(v, (list, tuple)) and any(isinstance(x, dict) for x in v))
        for v in value.values()
    )


def _scalar_dict_shape(raw: dict, fields: list | None):
    """形状 4：扁平字典 → key/value 两列（ErrorId 与技术性分页键隐去，列表值拍平）。"""
    hide = {"ErrorId"} | set(_TECH_KEYS)
    items = [(k, v) for k, v in raw.items()
             if k not in hide and not isinstance(v, dict)]
    if not items:
        return None
    if fields:
        wanted = set(fields)
        filtered = [(k, v) for k, v in items if k in wanted]
        if filtered:
            items = filtered
    return (["key", "value"], [(k, _compact(v)) for k, v in items])


_TECH_KEYS = frozenset({
    "has_more", "next_stock_page_index", "stock_page_index", "stock_page_count",
    "stock_page_size", "stock_total", "KlinePaged", "KlineTotal",
    "StockBatchPaged", "merged_pages", "id",
    "has_more_stock_batch", "next_stock_batch_index", "stock_batch_count",
    "stock_batch_end_index", "stock_batch_start_index",
})


def _cell(columns: dict, field: str, idx: int):
    col = columns.get(field)
    if not isinstance(col, (list, tuple)) or idx >= len(col):
        return None
    return col[idx]


def _compact(value, limit: int | None = None) -> str:
    if isinstance(value, (list, tuple)):
        items = [str(v) for v in value]
        if limit is not None and len(items) > limit:
            return "|".join(items[:limit]) + f" …(+{len(items) - limit})"
        return "|".join(items)
    return value
