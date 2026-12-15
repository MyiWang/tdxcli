"""能力预检测试：AccountTier 枚举、注册表内容、预检纯函数、config 集成、Service 挂钩。"""

import sys

import pytest
from typer.testing import CliRunner

from tdxcli import capabilities
from tdxcli.app import app
from tdxcli.capabilities import AccountTier, REGISTRY, extract_version, preflight_warnings
from tdxcli.dao.tqcenter_client import module_version
from tdxcli.exceptions import ParamError, TdxcliError
from tdxcli.service.base import BaseService

runner = CliRunner()


def exit_code(result) -> int:
    """CliRunner 直调 typer app，不经过 main() 的异常映射；复刻同一映射。"""
    exc = result.exception
    if isinstance(exc, SystemExit):
        return exc.code if isinstance(exc.code, int) else 0
    if isinstance(exc, TdxcliError):
        return exc.exit_code
    return result.exit_code


@pytest.fixture(autouse=True)
def isolated_config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("TDXCLI_CONFIG_DIR", str(tmp_path / "cfg"))
    return tmp_path / "cfg"


class FakeDao:
    """脚本化 fake：记录调用、返回预设响应，client_version 可计数。"""

    def __init__(self, responses, version="1.3.5"):
        self.responses = list(responses)
        self.calls = []
        self.version_queries = 0
        self._version = version

    def post(self, method, params):
        self.calls.append((method, params))
        return self.responses.pop(0)

    def client_version(self):
        self.version_queries += 1
        return self._version

    def close(self):
        pass


class TestAccountTier:
    def test_ordering(self):
        assert AccountTier.PUJI < AccountTier.PUJI_PLUS < AccountTier.PRO

    def test_labels(self):
        assert [m.label for m in AccountTier] == ["普及版", "普及增强版", "专业版"]

    def test_parse_accepts_label_name_and_member(self):
        assert AccountTier.parse("专业版") is AccountTier.PRO
        assert AccountTier.parse("PUJI_PLUS") is AccountTier.PUJI_PLUS
        assert AccountTier.parse(AccountTier.PUJI) is AccountTier.PUJI

    def test_parse_invalid_lists_all_tiers(self):
        with pytest.raises(ParamError) as exc:
            AccountTier.parse("至尊版")
        assert "普及版 / 普及增强版 / 专业版" in str(exc.value)


class TestRegistry:
    def test_permission_gates_match_official_docs(self):
        assert REGISTRY["get_zdt_data"].min_tier is AccountTier.PUJI_PLUS
        assert REGISTRY["get_exday_data"].min_tier is AccountTier.PRO
        assert REGISTRY["get_zdt_data"].note  # 记录权限依据与普及版实测表现
        assert REGISTRY["get_exday_data"].note

    def test_beta_entries_have_no_version(self):
        for method in ("get_domain_list", "get_deepwarn_data"):
            assert REGISTRY[method].beta is True
            assert REGISTRY[method].min_version is None

    def test_version_entries_are_semver(self):
        for req in REGISTRY.values():
            if req.min_version is not None:
                assert capabilities._parse_version(req.min_version) is not None

    def test_note_only_entries_gate_nothing(self):
        req = REGISTRY["get_market_data"]
        assert req.min_tier is None and req.min_version is None and req.beta is False


class TestPreflightWarnings:
    def test_unknown_method_no_warnings(self):
        assert preflight_warnings("get_trading_dates", tier=AccountTier.PUJI,
                                  client_version=None) == []

    def test_zdt_data_below_tier_warns_with_workaround(self):
        out = preflight_warnings("get_zdt_data", tier=AccountTier.PUJI, client_version=None)
        assert len(out) == 1
        assert "普及增强版" in out[0]
        assert "恒 0" in out[0]  # 普及版实测表现随警告给出，便于判断数据可信度

    def test_zdt_data_at_tier_silent(self):
        assert preflight_warnings("get_zdt_data", tier=AccountTier.PUJI_PLUS,
                                  client_version=None) == []

    def test_exday_data_requires_pro(self):
        assert len(preflight_warnings("get_exday_data", tier=AccountTier.PUJI_PLUS,
                                      client_version=None)) == 1
        assert preflight_warnings("get_exday_data", tier=AccountTier.PRO,
                                  client_version=None) == []

    def test_beta_warns_even_with_new_client(self):
        out = preflight_warnings("get_domain_list", tier=AccountTier.PRO,
                                 client_version="9.9.9")
        assert len(out) == 1
        assert "内测" in out[0]

    def test_version_gate_boundary(self):
        old = preflight_warnings("formula_set", tier=AccountTier.PRO, client_version="1.3.5")
        assert len(old) == 1 and "1.3.6" in old[0]
        assert preflight_warnings("formula_set", tier=AccountTier.PRO,
                                  client_version="1.3.6") == []
        assert preflight_warnings("formula_set", tier=AccountTier.PRO,
                                  client_version="1.3.10") == []

    def test_version_unknown_skips_check(self):
        # HTTP 通道 client_version 恒为 None：不做版本预检，不误报
        assert preflight_warnings("formula_set", tier=AccountTier.PRO,
                                  client_version=None) == []

    def test_note_only_entry_silent(self):
        assert preflight_warnings("get_market_data", tier=AccountTier.PUJI,
                                  client_version="1.0.0") == []


class TestExtractVersion:
    def test_top_level(self):
        assert extract_version({"name": "tqcenter", "version": "1.3.6"}) == "1.3.6"

    def test_value_wrapped(self):
        raw = {"ErrorId": "0", "Value": {"name": "tqcenter", "version": "1.3.1"}}
        assert extract_version(raw) == "1.3.1"

    def test_missing_returns_none(self):
        assert extract_version({"ErrorId": "0"}) is None
        assert extract_version(None) is None
        assert extract_version("1.3.6") is None


class TestConfigIntegration:
    def test_set_get_roundtrip(self):
        result = runner.invoke(app, ["config", "set", "account_tier", "专业版"])
        assert exit_code(result) == 0
        result = runner.invoke(app, ["config", "get", "account_tier"])
        assert exit_code(result) == 0
        assert "专业版" in result.output

    def test_set_invalid_exit_2(self):
        result = runner.invoke(app, ["config", "set", "account_tier", "至尊版"])
        assert exit_code(result) == 2
        assert "普及版 / 普及增强版 / 专业版" in str(result.exception)

    def test_show_lists_account_tier(self):
        result = runner.invoke(app, ["config", "show"])
        assert exit_code(result) == 0
        assert "account_tier" in result.output
        assert "普及版" in result.output

    def test_env_override(self, monkeypatch):
        monkeypatch.setenv("TDXCLI_ACCOUNT_TIER", "专业版")
        result = runner.invoke(app, ["config", "get", "account_tier"])
        assert exit_code(result) == 0
        assert "专业版" in result.output and "(env)" in result.output

    def test_env_invalid_exit_2(self, monkeypatch):
        monkeypatch.setenv("TDXCLI_ACCOUNT_TIER", "至尊版")
        result = runner.invoke(app, ["config", "get", "account_tier"])
        assert exit_code(result) == 2


class TestModuleVersionFallback:
    """HTTP 通道版本兜底：直接调 tqcenter 模块的 get_version（不 initialize）。

    tqcenter.py 与 HTTP 网关随同一客户端打包发布、版本一致，故模块版本即网关版本；
    用假 tqcenter 模块测试，避免依赖真包（numpy/pandas）。importlib 按模块名缓存，
    每个用例前后需清理 sys.modules 中的 "tqcenter"。
    """

    FAKE_TQ = (
        "class _Tq:\n"
        "    def get_version(self):\n"
        "        return {'name': 'tqcenter', 'version': '%s'}\n"
        "tq = _Tq()\n"
    )

    @pytest.fixture
    def fresh_tqcenter_module(self, tmp_path):
        saved = sys.modules.pop("tqcenter", None)
        yield
        sys.modules.pop("tqcenter", None)
        if saved is not None:
            sys.modules["tqcenter"] = saved
        if str(tmp_path) in sys.path:
            sys.path.remove(str(tmp_path))

    def test_reads_version_via_get_version(self, tmp_path, fresh_tqcenter_module):
        (tmp_path / "tqcenter.py").write_text(self.FAKE_TQ % "1.3.6", encoding="utf-8")
        assert module_version(str(tmp_path)) == "1.3.6"

    def test_missing_path_returns_none(self, tmp_path, fresh_tqcenter_module):
        assert module_version(str(tmp_path)) is None  # 目录下无 tqcenter.py
        assert module_version("") is None

    def test_no_tq_attribute_returns_none(self, tmp_path, fresh_tqcenter_module):
        (tmp_path / "tqcenter.py").write_text("x = 1\n", encoding="utf-8")
        assert module_version(str(tmp_path)) is None

    def test_import_failure_returns_none(self, tmp_path, fresh_tqcenter_module):
        (tmp_path / "tqcenter.py").write_text("raise ImportError('boom')\n", encoding="utf-8")
        assert module_version(str(tmp_path)) is None

    def test_http_channel_falls_back_to_module(self, tmp_path, capsys, monkeypatch,
                                               fresh_tqcenter_module):
        (tmp_path / "tqcenter.py").write_text(self.FAKE_TQ % "1.3.5", encoding="utf-8")
        monkeypatch.setenv("TDX_TQCENTER_PATH", str(tmp_path))
        dao = FakeDao([{"Value": 1}], version=None)  # HTTP 通道形态：通道查不到版本
        BaseService(dao).call("formula_set", {})
        err = capsys.readouterr().err
        assert "1.3.6" in err and "1.3.5" in err  # 需 1.3.6，模块兜底读到 1.3.5

    def test_dao_version_takes_precedence(self, tmp_path, capsys, monkeypatch,
                                          fresh_tqcenter_module):
        (tmp_path / "tqcenter.py").write_text(self.FAKE_TQ % "1.3.0", encoding="utf-8")
        monkeypatch.setenv("TDX_TQCENTER_PATH", str(tmp_path))
        dao = FakeDao([{"Value": 1}], version="1.3.6")  # 通道查得到且达标
        BaseService(dao).call("formula_set", {})
        assert capsys.readouterr().err == ""  # 走了文件里 1.3.0 就会告警——无告警即通道优先

    def test_fallback_resolved_once_per_service(self, tmp_path, capsys, monkeypatch,
                                                fresh_tqcenter_module):
        (tmp_path / "tqcenter.py").write_text(self.FAKE_TQ % "1.3.5", encoding="utf-8")
        monkeypatch.setenv("TDX_TQCENTER_PATH", str(tmp_path))
        dao = FakeDao([{"Value": 1}, {"Value": 2}], version=None)
        svc = BaseService(dao)
        svc.call("formula_set", {})
        svc.call("formula_set", {})
        captured = capsys.readouterr()
        assert dao.version_queries == 1  # 版本解析每实例仅一次（第二次命中缓存，不再查通道/模块）
        assert captured.err.count("[预检]") == 2  # 缓存的是版本值不是警告：每次违反条件的调用都警告


class TestServicePreflight:
    def test_version_warning_to_stderr_and_call_proceeds(self, capsys):
        dao = FakeDao([{"Value": 1}], version="1.3.5")
        BaseService(dao).call("formula_set", {})
        captured = capsys.readouterr()
        assert "[预检]" in captured.err and "1.3.6" in captured.err
        assert captured.out == ""  # stdout 只有数据
        assert dao.calls == [("formula_set", {})]  # 警告不阻断调用

    def test_ungated_method_no_stderr(self, capsys):
        dao = FakeDao([{"Value": 1}])
        BaseService(dao).call("get_trading_dates", {})
        assert capsys.readouterr().err == ""

    def test_tier_warning_from_default_config(self, capsys):
        dao = FakeDao([{"ZDTStatusNow": 0}], version=None)
        BaseService(dao).call("get_zdt_data", {})
        captured = capsys.readouterr()
        assert "普及增强版" in captured.err and "普及版" in captured.err

    def test_client_version_queried_once_per_service(self):
        dao = FakeDao([{"Value": 1}, {"Value": 2}], version="1.3.5")
        svc = BaseService(dao)
        svc.call("formula_set", {})
        svc.call("formula_set", {})
        assert dao.version_queries == 1

    def test_call_paged_preflight_once(self, capsys):
        dao = FakeDao([{"ZDTStatusNow": 0}], version=None)
        BaseService(dao).call_paged("get_zdt_data", {})
        assert capsys.readouterr().err.count("[预检]") == 1
