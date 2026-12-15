"""tdxcli 持久化配置。

配置文件位置：`~/.tdxcli/config.json`（可用环境变量 TDXCLI_CONFIG_DIR 重定向，便于测试与多环境）。
生效优先级：环境变量 > 配置文件 > 内置默认值。

文件结构（嵌套；内存中以点号键访问）::

    {
      "channel": "http",
      "http":     {"url": "http://127.0.0.1:17709/", "timeout": 30.0},
      "tqcenter": {"path": ""},
      "account_tier": "普及版"    # 账户档位，供能力预检（见 tdxcli/capabilities.py）
    }

局域网备注（2026-12-14 实测，win32）：通达信客户端运行时 17709 端口仅绑定
127.0.0.1（netstat: TCP 127.0.0.1:17709 LISTENING），无法局域网直连。远程访问需在
客户端所在机器做端口转发（如 `netsh interface portproxy` 或 SSH 隧道），再将转发
地址配置到 http.url。
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path

from . import capabilities
from .exceptions import ParamError

# 内置默认值（点号键）
DEFAULTS = {
    "channel": "http",
    "http.url": "http://127.0.0.1:17709/",
    "http.timeout": 30.0,
    "tqcenter.path": "",
    "account_tier": "普及版",  # AccountTier 档位名，非法值在 _coerce 报 ParamError
}

KNOWN_KEYS = tuple(DEFAULTS.keys())

# 环境变量即席覆盖
ENV_OVERRIDES = {
    "channel": "TDXCLI_CHANNEL",
    "http.url": "TDX_RPC_URL",
    "http.timeout": "TDXCLI_TIMEOUT",
    "tqcenter.path": "TDX_TQCENTER_PATH",
    "account_tier": "TDXCLI_ACCOUNT_TIER",
}

_SOURCE_DEFAULT = "default"
_SOURCE_FILE = "file"
_SOURCE_ENV = "env"


@dataclass
class Entry:
    """单个配置项的生效值与来源。"""

    key: str
    value: object
    source: str  # default | file | env


def config_dir() -> Path:
    return Path(os.environ.get("TDXCLI_CONFIG_DIR", str(Path.home() / ".tdxcli")))


def config_file() -> Path:
    return config_dir() / "config.json"


def effective() -> dict:
    """解析全部配置项的生效值（含来源），返回 {点号键: Entry}。"""
    entries = {k: Entry(k, _coerce(k, v), _SOURCE_DEFAULT) for k, v in DEFAULTS.items()}

    file_flat = _read_file_flat()
    for k, v in file_flat.items():
        if k in entries:
            entries[k] = Entry(k, _coerce(k, v), _SOURCE_FILE)

    for k, env_name in ENV_OVERRIDES.items():
        raw = os.environ.get(env_name)
        if raw:  # 空字符串视为未设置
            entries[k] = Entry(k, _coerce(k, raw), _SOURCE_ENV)
    return entries


def get_entry(key: str) -> Entry:
    if key not in KNOWN_KEYS:
        raise ParamError(f"未知配置键: {key}，可用: {', '.join(KNOWN_KEYS)}")
    return effective()[key]


def set_value(key: str, value) -> None:
    """把单个配置项写入配置文件（不校验业务合法性，校验在 Controller 层）。"""
    if key not in KNOWN_KEYS:
        raise ParamError(f"未知配置键: {key}，可用: {', '.join(KNOWN_KEYS)}")
    flat = _read_file_flat()
    flat[key] = value
    path = config_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_nested_from_flat(flat), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


# ---------------------------------------------------------------- 内部工具

def _coerce(key: str, value):
    """按键做最小类型收敛（env 读进来都是字符串）。"""
    if key == "http.timeout":
        try:
            return float(value)
        except (TypeError, ValueError):
            raise ParamError(f"http.timeout 需为数字（秒）: {value!r}")
    if key == "account_tier":
        return capabilities.AccountTier.parse(value).label
    return value


def _read_file_flat() -> dict:
    path = config_file()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise ParamError(f"配置文件不是合法 JSON: {path}")
    if not isinstance(data, dict):
        raise ParamError(f"配置文件顶层必须是对象: {path}")
    return _flat_from_nested(data)


def _flat_from_nested(data: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in data.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flat_from_nested(v, key + "."))
        else:
            out[key] = v
    return out


def _nested_from_flat(flat: dict) -> dict:
    nested: dict = {}
    for key, value in flat.items():
        parts = key.split(".")
        node = nested
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value
    return nested
