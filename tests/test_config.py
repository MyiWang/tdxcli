"""config 模块测试：默认值 / 持久化 / 环境变量覆盖优先级。"""

import json

import pytest

from tdxcli import config as cfg
from tdxcli.exceptions import ParamError


@pytest.fixture(autouse=True)
def isolated_config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("TDXCLI_CONFIG_DIR", str(tmp_path / "cfg"))
    return tmp_path / "cfg"


def test_defaults():
    snap = {k: e.value for k, e in cfg.effective().items()}
    assert snap["channel"] == "http"
    assert snap["http.url"] == "http://127.0.0.1:17709/"
    assert snap["http.timeout"] == 30.0
    assert snap["tqcenter.path"] == ""
    assert all(e.source == "default" for e in cfg.effective().values())


def test_set_then_get_from_file():
    cfg.set_value("channel", "tqcenter")
    entry = cfg.get_entry("channel")
    assert entry.value == "tqcenter"
    assert entry.source == "file"
    # 配置文件真实落盘且为嵌套结构
    data = json.loads((cfg.config_file()).read_text(encoding="utf-8"))
    assert data == {"channel": "tqcenter"}


def test_set_unknown_key_raises():
    with pytest.raises(ParamError):
        cfg.set_value("nope.key", 1)


def test_env_overrides_file(monkeypatch):
    cfg.set_value("channel", "tqcenter")
    monkeypatch.setenv("TDXCLI_CHANNEL", "http")
    assert cfg.get_entry("channel").value == "http"
    assert cfg.get_entry("channel").source == "env"


def test_env_url_and_path(monkeypatch):
    monkeypatch.setenv("TDX_RPC_URL", "http://192.168.1.50:17709/")
    monkeypatch.setenv("TDX_TQCENTER_PATH", "D:/new_tdx/PYPlugins/user")
    assert cfg.get_entry("http.url").value == "http://192.168.1.50:17709/"
    assert cfg.get_entry("tqcenter.path").value == "D:/new_tdx/PYPlugins/user"


def test_timeout_env_coerced_to_float(monkeypatch):
    monkeypatch.setenv("TDXCLI_TIMEOUT", "5")
    assert cfg.get_entry("http.timeout").value == 5.0


def test_corrupt_file_raises():
    cfg.config_file().parent.mkdir(parents=True, exist_ok=True)
    cfg.config_file().write_text("{not json", encoding="utf-8")
    with pytest.raises(ParamError):
        cfg.effective()
