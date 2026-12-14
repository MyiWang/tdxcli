"""Controller 层参数校验：只把关请求本身的格式与枚举约束。

格式非法在这里报 ParamError（exit 2）；业务合法性（代码是否存在、数据是否
可得）交给 tdx / Service 层。所有函数返回规范化后的值或抛 ParamError。
"""

import re
from pathlib import Path

from .. import config as cfg
from ..constants import (
    CHANNELS,
    DIVIDEND_TYPES,
    FORMULA_KIND_NAMES,
    MARKET_SUFFIXES,
    OUTPUT_FORMATS,
    PERIODS,
)
from ..exceptions import ParamError
from ..service.formula_service import parse_formula_arg

# 批量公式单次股票数上限（docs/08/12：domain=-1 时最多 500 只）
MAX_SCAN_STOCKS = 500

_SUFFIX_RE = "|".join(MARKET_SUFFIXES)
_CODE_RE = re.compile(rf"^[0-9A-Za-z]{{4,8}}\.(?:{_SUFFIX_RE})$")
_DATE_RE = re.compile(r"^\d{8}$")
_METHOD_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MARKET_RE = re.compile(r"^[A-Z]{1,4}$")


def stock_code(value: str, name: str = "证券代码") -> str:
    v = value.strip()
    if "." in v:
        left, _, suffix = v.rpartition(".")
        v = f"{left}.{suffix.upper()}"
    if not _CODE_RE.match(v):
        raise ParamError(
            f"{name} 格式不合法: {value!r}，应为 代码.市场，如 688318.SH / 600000.SZ"
        )
    return v


def stock_codes(values, name: str = "证券代码") -> list:
    items = [v for v in values if v and v.strip()]
    if not items:
        raise ParamError(f"{name}不能为空")
    return [stock_code(v, name) for v in items]


def period(value: str) -> str:
    v = value.strip()
    if v not in PERIODS:
        raise ParamError(f"period 不合法: {value!r}，可选: {', '.join(PERIODS)}")
    return v


def dividend(value: str) -> str:
    v = value.strip()
    if v not in DIVIDEND_TYPES:
        raise ParamError(f"dividend 不合法: {value!r}，可选: {', '.join(DIVIDEND_TYPES)}")
    return v


def date8(value: str, name: str) -> str:
    """可选日期（空串=不限制），格式 YYYYMMDD（docs: 日期格式必须是 YYYYMMDD 等）。"""
    v = value.strip()
    if not v:
        return ""
    if not _DATE_RE.match(v):
        raise ParamError(f"{name} 格式不合法: {value!r}，应为 YYYYMMDD")
    return v


def count(value: int) -> int:
    if value != -1 and value < 1:
        raise ParamError(f"count 不合法: {value}，应为 -1（全量）或正整数")
    return value


def market(value: str) -> str:
    v = value.strip().upper()
    if not _MARKET_RE.match(v):
        raise ParamError(f"market 不合法: {value!r}（文档注明 get_trading_dates 暂固定为 SH）")
    return v


def digits(value: str, name: str) -> str:
    """纯数字字符串（如 get_stock_list 的 market 分类号、板块代码等）。"""
    v = value.strip()
    if not v.isdigit():
        raise ParamError(f"{name} 需为纯数字: {value!r}")
    return v


def url(value: str) -> str:
    v = value.strip()
    if not (v.startswith("http://") or v.startswith("https://")):
        raise ParamError(f"url 不合法: {value!r}，应以 http:// 或 https:// 开头")
    return v


def timeout(value) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ParamError(f"timeout 需为数字（秒）: {value!r}")
    if v <= 0:
        raise ParamError(f"timeout 必须大于 0: {v}")
    return v


def channel(value: str) -> str:
    v = value.strip()
    if v not in CHANNELS:
        raise ParamError(f"channel 不合法: {value!r}，可选: {'/'.join(CHANNELS)}")
    return v


def fmt(value: str) -> str:
    v = value.strip()
    if v not in OUTPUT_FORMATS:
        raise ParamError(f"format 不合法: {value!r}，可选: {'/'.join(OUTPUT_FORMATS)}")
    return v


def method(value: str) -> str:
    v = value.strip()
    if not _METHOD_RE.match(v):
        raise ParamError(f"method 名不合法: {value!r}，应为 tdx 函数名，如 get_market_data")
    return v


def field_list(value: str) -> list:
    """逗号分隔字段串 → 列表；空串 → []。"""
    items = [p.strip() for p in (value or "").split(",") if p.strip()]
    return items


def config_key(value: str) -> str:
    v = value.strip()
    if v not in cfg.KNOWN_KEYS:
        raise ParamError(f"未知配置键: {value!r}，可用: {', '.join(cfg.KNOWN_KEYS)}")
    return v


def formula_kind(value: str) -> str:
    """公式种类：zb 技术指标 / xg 条件选股 / exp 专家系统。"""
    v = value.strip().lower()
    if v not in FORMULA_KIND_NAMES:
        raise ParamError(f"公式种类不合法: {value!r}，可选: {'/'.join(FORMULA_KIND_NAMES)}")
    return v


def formula_arg(value: str) -> str:
    """公式参数串：空串（用公式默认参数）或纯数字逗号分隔（docs/08，最多 16 个）。"""
    v = (value or "").strip()
    if not v:
        return ""
    try:
        parse_formula_arg(v)
    except ValueError as exc:
        raise ParamError(str(exc))
    return v.replace("，", ",")


def xsflag(value: int) -> int:
    """数据精度：-1 公式默认精度，0~8 指定小数位（docs/08）。"""
    if value != -1 and not (0 <= value <= 8):
        raise ParamError(f"xsflag 不合法: {value}，应为 -1（默认精度）或 0~8")
    return value


def scan_stock_limit(codes: list) -> list:
    """批量公式 stock_list 上限（docs/08/12：domain=-1 时最多 500 只）。"""
    if len(codes) > MAX_SCAN_STOCKS:
        raise ParamError(f"批量公式 stock_list 最多 {MAX_SCAN_STOCKS} 只: 收到 {len(codes)} 只")
    return codes


def tqcenter_path(value: str) -> str:
    """tqcenter 客户端路径：展开 ~；路径下无 tqcenter.py 仅警告不阻断（允许先配置后安装）。"""
    v = str(value).strip()
    expanded = str(Path(v).expanduser()) if v else ""
    if expanded:
        marker = Path(expanded) / "tqcenter.py"
        if not marker.is_file():
            print(f"[警告] 路径下未找到 tqcenter.py: {marker}（当前不可用，仅保存配置）")
    return expanded
