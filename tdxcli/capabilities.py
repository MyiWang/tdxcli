"""tdx 能力需求注册表：方法级的账户档位门控与 tqcenter 版本门控知识。

本模块把「哪些 tq.* 方法需要什么账户权限 / 哪个版本才实现」收拢在 CLI 内（不进
skill 文档），供 Service 层在调用前做 stderr 预检警告——只提示、不阻断，stdout
数据不受污染；服务端自身的错误仍按既有 TdxBusinessError 路径透传。

登记依据（内容以官方文档与版本页为准，修订随 docs 快照同步流程进行，见
docs/README.md 的同步流程第 3 步）：

**账户档位模型**（用户 2026-12-16 拍板）：一维有序枚举
``普及版 < 普及增强版（含短线宝） < 专业版（含专业分析）``。
官方文档明确标注「此函数需要XX权限」的方法与档位映射：

- ``get_zdt_data``：「此函数需要通达信客户端有短线宝权限（普及增强版、财富版、
  专业版等）」（docs 基线快照 03_行情类信息/14_获取股票涨跌停数据get_zdt_data.md）
  → 需 ≥ 普及增强版；财富版等「等」内版本按就近下界归入普及增强档。
- ``get_exday_data``：「此函数需要通达信客户端有专业分析权限（专业版等）」
  （docs 基线快照 03_行情类信息/13_获取日线资金统计数据get_exday_data.md）
  → 需 ≥ 专业版。

**与档位正交的数据包事实**（只记 note，不门控）：Level2 行情与档位无关——普及版
可带普通 Level2（非交易时间下载对齐分钟线后分钟线可用），专业版 Level2 才支持
盘中下载；港美股快照无实时权限时为延时 15 分钟数据（数据仍返回）。

**版本登记规则**（用户 2026-12-16 拍板）：

- 内测版引入的接口用 ``beta=True`` 特殊标记登记（不占用语义化版本号），记引入
  日期；官方正式发布出现特定版本号后回填 ``min_version`` 并去掉 beta 标记。
  先例：formula_set 2026-11-27 内测条目引入，2026-12-04 随 1.3.6 转正。
- ``min_version`` 只登记版本页明确带版本号的**方法级**引入；参数级能力变化
  （如 front_ratio 等比复权类型）与无版本号条目不登记。
- 首个正式版（2026-01-17 正式发布）之前的接口在文档里没有版本号，一律视为
  「首个正式版即具备」，不做版本预检（``FIRST_OFFICIAL_VERSION`` 记录该规则，
  具体数值官方文档未记载，暂缺不阻塞）。
"""

import re
from dataclasses import dataclass
from enum import IntEnum

from .exceptions import ParamError

__all__ = ["AccountTier", "FIRST_OFFICIAL_VERSION", "Requirement", "REGISTRY",
           "preflight_warnings", "extract_version"]


class AccountTier(IntEnum):
    """账户档位，数值越大权限越全（比较语义：``tier < req.min_tier`` 即档位不足）。"""

    PUJI = 0  # 普及版（本机当前档位；带普通 Level2，分钟线可用）
    PUJI_PLUS = 1  # 普及增强版（含短线宝）
    PRO = 2  # 专业版（含专业分析）

    @property
    def label(self) -> str:
        """中文档位名（config 存储值与提示文案用）。"""
        return _LABELS[self]

    @classmethod
    def parse(cls, value) -> "AccountTier":
        """把配置值（中文档位名 / 成员名 / 枚举成员）解析为 AccountTier。

        非法值抛 ParamError（exit 2），列出全部可用档位。
        """
        if isinstance(value, cls):
            return value
        text = str(value).strip()
        for member in cls:
            if text in (member.label, member.name):
                return member
        raise ParamError(f"账户档位非法: {value!r}，可用: {' / '.join(m.label for m in cls)}")


_LABELS = {
    AccountTier.PUJI: "普及版",
    AccountTier.PUJI_PLUS: "普及增强版",
    AccountTier.PRO: "专业版",
}

# 首个正式版（2026-01-17 正式发布）的 tqcenter 版本号，官方文档未记载；见模块 docstring。
FIRST_OFFICIAL_VERSION: str | None = None


@dataclass(frozen=True)
class Requirement:
    """单个 tq.* 方法的预检需求；四个字段相互独立，命中才警告。"""

    min_tier: AccountTier | None = None  # 所需最低账户档位（None = 无档位门控）
    min_version: str | None = None  # 所需最低 tqcenter 版本（None = 不做版本预检）
    beta: bool = False  # 内测版引入：正式版客户端可能未实现，恒提示
    note: str = ""  # 补充事实（权限依据 / 正交数据包 / 实测表现 / 引入出处）


# 注册表：method -> Requirement。键为 tqcenter 方法名（call 透传与内置命令共用）。
# 修订随 docs 快照同步流程（docs/README.md 第 3 步）：内测转正回填、官方新增权限
# 标注补条目。登记依据均为官方文档/版本页，不臆测。
REGISTRY: dict[str, Requirement] = {
    # —— 账户档位门控（官方文档明确标注「此函数需要XX权限」的全部条目，2026-12-16 核对）——
    "get_zdt_data": Requirement(
        min_tier=AccountTier.PUJI_PLUS,
        note="需短线宝权限（官方：普及增强版、财富版、专业版等）；普及版实测返回恒 0，"
             "判断涨停用 more-info 的 FCAmo > 0 或选股公式 C128",
    ),
    "get_exday_data": Requirement(
        min_tier=AccountTier.PRO,
        note="需专业分析权限（官方：专业版等）；普及版实测（2026-12-16）：不报错"
             "（ErrorId=0）但无论 count 多大只返回最新 1 个交易日的记录，"
             "历史日线资金统计静默截断不可得",
    ),
    # —— 内测引入（转正后回填 min_version 并去掉 beta 标记）——
    "get_domain_list": Requirement(beta=True, note="2026-12-11 内测版引入"),
    "get_deepwarn_data": Requirement(beta=True, note="2026-12-11 内测版引入"),
    # —— 版本门控（仅登记版本页明确带号的方法级引入）——
    "get_sector_list_ds": Requirement(min_version="1.2.2", note="2026-09-30（1.2.2）引入"),
    "get_domain_sorthq": Requirement(min_version="1.2.2", note="2026-09-30（1.2.2）引入"),
    "get_stock_mark": Requirement(min_version="1.3.0", note="2026-10-16（1.3.0）引入"),
    "get_misc_data": Requirement(min_version="1.3.1", note="2026-10-23（1.3.1）引入"),
    "get_exmin_data": Requirement(min_version="1.3.2", note="2026-10-30（1.3.2）引入"),
    "formula_set": Requirement(min_version="1.3.6",
                               note="2026-11-27 内测引入，2026-12-04（1.3.6）转正"),
    # —— 正交数据包事实（只记 note，预检不产出警告）——
    "get_market_data": Requirement(
        note="分钟线周期需客户端 Level2 行情：普及版可带普通 Level2（非交易时间下载对齐"
             "分钟线后可用），专业版 Level2 才支持盘中下载；本机普及版实测分钟线可用",
    ),
    "get_market_snapshot": Requirement(
        note="港股/美股无实时行情权限时快照为延时 15 分钟数据（数据仍返回，非权限错误）",
    ),
}


def preflight_warnings(method: str, *, tier: AccountTier, client_version: str | None) -> list[str]:
    """返回调用 ``method`` 前的预检警告文案列表；无命中或条件满足时为空。

    纯函数：不打印、不抛错、不触网。beta 条目恒提示（无法从版本号推断内测能力）；
    档位按 IntEnum 比较；版本仅在双方都能解析为语义化版本时比较，客户端版本未知
    （HTTP 通道 / 老客户端无 get_version）则跳过版本预检。
    """
    req = REGISTRY.get(method)
    if req is None:
        return []
    out: list[str] = []
    if req.beta:
        out.append(f"{method} 为官方内测版引入的接口（{req.note}），正式版客户端可能未实现，调用可能报错")
    if req.min_tier is not None and tier < req.min_tier:
        out.append(f"{method} 需要账户档位 ≥ {req.min_tier.label}，当前配置 {tier.label}，"
                   f"返回数据可能为空或不完整（{req.note}）")
    if req.min_version is not None:
        required = _parse_version(req.min_version)
        actual = _parse_version(client_version)
        if required is not None and actual is not None and actual < required:
            out.append(f"{method} 需要 tqcenter ≥ {req.min_version}（{req.note}），"
                       f"当前客户端 {client_version}，可能未实现该接口")
    return out


def extract_version(raw: object) -> str | None:
    """从 ``get_version`` 的 rawdata 中提取版本号字符串；找不到返回 None。

    文档样例返回 {"name": "tqcenter", "version": "1.3.1", "date": ...}，
    兼容 {"ErrorId": "0", "Value": {...}} 信封包裹两种形态。
    """
    if not isinstance(raw, dict):
        return None
    for node in (raw, raw.get("Value")):
        if isinstance(node, dict) and isinstance(node.get("version"), (str, int, float)):
            return str(node["version"])
    return None


def _parse_version(value: str | None) -> tuple[int, ...] | None:
    """'1.3.6' -> (1, 3, 6)；解析失败返回 None（预检跳过，不误报）。

    get_version 文档样例为三段式版本号；前缀匹配数字段，忽略非数字后缀。
    长度不等的元组按 Python 序比较（(1,3) < (1,3,0)），三段式输入下无歧义。
    """
    if not value:
        return None
    m = re.search(r"\d+(?:\.\d+){0,3}", str(value))
    if m is None:
        return None
    return tuple(int(part) for part in m.group(0).split("."))
