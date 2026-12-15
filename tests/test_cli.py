"""CLI 级测试：config 命令持久化、校验退出码、mock DAO 全链路。"""

import json

import pytest
from typer.testing import CliRunner

from tdxcli.app import app
from tdxcli.exceptions import RpcConnectionError, TdxcliError

runner = CliRunner()


def exit_code(result) -> int:
    """CliRunner 直调 typer app，不经过 main() 的异常映射；此处复刻同一映射。

    生产路径的退出码（SystemExit）已在真实进程冒烟中验证。
    """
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


@pytest.fixture
def fake_dao(monkeypatch):
    """把 create_dao 替换为脚本化 FakeDao，返回它以便断言。"""

    class FakeDao:
        def __init__(self, responses):
            self.responses = list(responses)
            self.calls = []

        def post(self, method, params):
            self.calls.append((method, params))
            return self.responses.pop(0)

        def client_version(self):
            return None  # 预检 fake 通道无版本

        def close(self):
            pass

    holder = {}

    def _factory(channel=None, url=None, timeout=None):
        assert holder["responses"], "脚本化响应已耗尽"
        dao = FakeDao(holder["responses"])
        holder["dao"] = dao
        return dao

    monkeypatch.setattr("tdxcli.controller.common.create_dao", _factory)
    holder["factory"] = _factory
    return holder


class TestConfigCommand:
    def test_show_defaults(self):
        result = runner.invoke(app, ["config", "show"])
        assert exit_code(result) == 0
        assert "channel" in result.output
        assert "http://127.0.0.1:17709/" in result.output

    def test_set_get_roundtrip(self):
        result = runner.invoke(app, ["config", "set", "channel", "tqcenter"])
        assert exit_code(result) == 0
        result = runner.invoke(app, ["config", "get", "channel"])
        assert exit_code(result) == 0
        assert "tqcenter" in result.output

    def test_set_unknown_key_exit_2(self):
        result = runner.invoke(app, ["config", "set", "nope", "1"])
        assert exit_code(result) == 2

    def test_set_bad_url_exit_2(self):
        result = runner.invoke(app, ["config", "set", "http.url", "not-a-url"])
        assert exit_code(result) == 2

    def test_set_bad_channel_exit_2(self):
        result = runner.invoke(app, ["config", "set", "channel", "grpc"])
        assert exit_code(result) == 2

    def test_set_tqcenter_path_with_marker_no_warning(self, tmp_path):
        path = tmp_path / "PYPlugins" / "user"
        path.mkdir(parents=True)
        (path / "tqcenter.py").write_text("# tqcenter", encoding="utf-8")
        result = runner.invoke(app, ["config", "set", "tqcenter.path", str(path)])
        assert exit_code(result) == 0
        assert "警告" not in result.output
        result = runner.invoke(app, ["config", "get", "tqcenter.path"])
        # rich 在窄终端会把长路径折行，比较时去掉换行
        assert str(path) in result.output.replace("\n", "")


class TestGlobalOptions:
    def test_bad_channel_exit_2(self):
        result = runner.invoke(app, ["--channel", "grpc", "config", "show"])
        assert exit_code(result) == 2

    def test_bad_format_exit_2(self):
        result = runner.invoke(app, ["--format", "xml", "config", "show"])
        assert exit_code(result) == 2


class TestValidationExitCodes:
    def test_bad_code_exit_2(self):
        result = runner.invoke(app, ["market", "kline", "688318"])
        assert exit_code(result) == 2

    def test_bad_period_exit_2(self):
        result = runner.invoke(app, ["market", "kline", "688318.SH", "--period", "3d"])
        assert exit_code(result) == 2

    def test_bad_date_exit_2(self):
        result = runner.invoke(app, ["market", "kline", "688318.SH", "--start", "2026-1-1"])
        assert exit_code(result) == 2

    def test_call_bad_method_name_exit_2(self):
        result = runner.invoke(app, ["call", "1bad"])
        assert exit_code(result) == 2

    def test_call_bad_params_json_exit_2(self):
        result = runner.invoke(app, ["call", "get_version", "--params-json", "[1,2]"])
        assert exit_code(result) == 2

    def test_call_bad_param_kv_exit_2(self):
        result = runner.invoke(app, ["call", "get_version", "--param", "no_equal_sign"])
        assert exit_code(result) == 2


class TestCallCommand:
    def test_call_params_flow_to_dao(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0", "Value": 1}]
        result = runner.invoke(app, [
            "call", "get_trading_dates", "--params-json", '{"market":"SH"}', "-p", "count=5",
        ])
        assert exit_code(result) == 0
        method, params = fake_dao["dao"].calls[0]
        assert method == "get_trading_dates"
        assert params == {"market": "SH", "count": 5}

    def test_call_smart_values(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0"}]
        result = runner.invoke(app, [
            "call", "get_market_data", "-p", "count=-1", "-p", "fill_data=true",
            "-p", "stock_list=[\"688318.SH\"]",
        ])
        assert exit_code(result) == 0
        _, params = fake_dao["dao"].calls[0]
        assert params["count"] == -1
        assert params["fill_data"] is True
        assert params["stock_list"] == ["688318.SH"]

    def test_call_business_error_exit_1(self, fake_dao):
        fake_dao["responses"] = [{"error": {"code": -32601, "message": "MCP不支持该tqcenter方法名"}}]
        result = runner.invoke(app, ["call", "get_version"])
        assert exit_code(result) == 1


class TestMarketCommands:
    def test_kline_json_full_chain(self, fake_dao):
        fake_dao["responses"] = [{
            "ErrorId": "0",
            "Value": {"688318.SH": {"Close": ["57.55"], "Date": ["20261214"], "ErrorId": "0"}},
            "has_more": False,
        }]
        result = runner.invoke(app, [
            "--format", "json", "market", "kline", "688318.SH", "--count", "1",
        ])
        assert exit_code(result) == 0
        data = json.loads(result.output)
        assert data["Value"]["688318.SH"]["Close"] == ["57.55"]
        method, params = fake_dao["dao"].calls[0]
        assert method == "get_market_data"
        assert params["stock_list"] == ["688318.SH"]
        assert params["count"] == 1
        assert params["dividend_type"] == "none"

    def test_trading_dates_csv(self, fake_dao):
        fake_dao["responses"] = [{"Date": ["20260101"], "ErrorId": "0"}]
        result = runner.invoke(app, [
            "--format", "csv", "market", "trading-dates", "--count", "1",
        ])
        assert exit_code(result) == 0
        assert result.output.strip().splitlines() == ["Date", "20260101"]

    def test_snapshot_table_transposed(self, fake_dao):
        fake_dao["responses"] = [{
            "ErrorId": "0",
            "Value": {"688318.SH": {"Now": "57.55", "Volume": "35000"}},
        }]
        result = runner.invoke(app, ["market", "snapshot", "688318.SH"])
        assert exit_code(result) == 0
        assert "688318.SH" in result.output
        assert "57.55" in result.output


class TestConnectionError:
    def test_exit_3(self, monkeypatch):
        def _factory(channel=None, url=None, timeout=None):
            raise RpcConnectionError("无法连接 tdx HTTP 服务")

        monkeypatch.setattr("tdxcli.controller.common.create_dao", _factory)
        result = runner.invoke(app, ["market", "trading-dates", "--count", "1"])
        assert exit_code(result) == 3
