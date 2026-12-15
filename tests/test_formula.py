"""Phase 2 公式域测试：预热引擎 / Service 编排 / 校验器 / CLI。"""

import re

import pytest
from typer.testing import CliRunner

from tdxcli.app import app
from tdxcli.constants import WARMUP_DEFAULT
from tdxcli.controller import validators as V
from tdxcli.exceptions import ParamError, TdxBusinessError, TdxcliError
from tdxcli.service.formula_service import (
    FormulaService,
    parse_formula_arg,
    resolve_warmup,
)

runner = CliRunner()


def exit_code(result) -> int:
    exc = result.exception
    if isinstance(exc, SystemExit):
        return exc.code if isinstance(exc.code, int) else 0
    if isinstance(exc, TdxcliError):
        return exc.exit_code
    return result.exit_code


class TestWarmupEngine:
    def test_parse_empty_uses_defaults(self):
        assert parse_formula_arg("") == []
        assert parse_formula_arg("  ") == []

    def test_parse_params(self):
        assert parse_formula_arg("12,26,9") == [12.0, 26.0, 9.0]
        assert parse_formula_arg("12，26") == [12.0, 26.0]  # 中文逗号

    def test_parse_bad(self):
        with pytest.raises(ValueError):
            parse_formula_arg("12,abc")

    def test_default_250(self):
        assert resolve_warmup("", None) == WARMUP_DEFAULT
        assert resolve_warmup("12,26,9", None) == 250

    def test_explicit_overrides(self):
        assert resolve_warmup("", 500) == 500
        assert resolve_warmup("12,26,9", 300) == 300

    def test_max_param_floor(self):
        # MA(250) → 地板 = 250×2 = 500，覆盖慢收敛递归指标
        assert resolve_warmup("250", None) == 500
        assert resolve_warmup("200", 100) == 400  # 显式值低于地板时地板生效

    def test_explicit_zero_falls_back_to_default(self):
        assert resolve_warmup("", 0) == WARMUP_DEFAULT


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


class TestFormulaService:
    def test_indicator_two_step_warmup_flow(self):
        dao = FakeDao([{"ErrorId": "0", "Msg": "设置成功"}, {"ErrorId": "0", "Value": {"DIF": [1.0]}}])
        svc = FormulaService(dao)
        out = svc.indicator(stock_code="688318.SH", formula_name="MACD",
                            formula_arg="12,26,9", dividend_type="front")
        assert out["Value"] == {"DIF": [1.0]}
        assert [c[0] for c in dao.calls] == ["formula_set_data_info", "formula_zb"]
        set_params = dao.calls[0][1]
        assert set_params == {
            "stock_code": "688318.SH", "stock_period": "1d",
            "count": 250, "dividend_type": 1,  # front → int 1；预热默认 250
        }
        assert dao.calls[1][1] == {"formula_name": "MACD", "formula_arg": "12,26,9", "xsflag": -1}

    def test_indicator_xg_has_no_xsflag(self):
        dao = FakeDao([{"ErrorId": "0"}, {"ErrorId": "0"}])
        FormulaService(dao).indicator(stock_code="000001.SZ", formula_name="UPN",
                                      formula_arg="3", kind="xg")
        assert dao.calls[1][0] == "formula_xg"
        assert "xsflag" not in dao.calls[1][1]

    def test_indicator_warmup_floor_from_args(self):
        dao = FakeDao([{"ErrorId": "0"}, {"ErrorId": "0"}])
        FormulaService(dao).indicator(stock_code="688318.SH", formula_name="MA",
                                      formula_arg="250")
        assert dao.calls[0][1]["count"] == 500  # max(250 默认, 250×2 地板)

    def test_scan_no_warmup_step(self):
        dao = FakeDao([{"ErrorId": "0", "000001.SZ": {"UP3": ["1"]}}])
        out = FormulaService(dao).scan(
            formula_name="UPN", formula_arg="3",
            stock_list=["000001.SZ", "688318.SH"], kind="xg", count=5)
        assert len(dao.calls) == 1  # 批量公式无需预热
        assert dao.calls[0][0] == "formula_process_mul_xg"
        assert dao.calls[0][1]["dividend_type"] == 0
        assert out["000001.SZ"]["UP3"] == ["1"]

    def test_scan_dividend_mapping(self):
        dao = FakeDao([{"ErrorId": "0"}])
        FormulaService(dao).scan(formula_name="CYX", stock_list=["688318.SH"],
                                 kind="zb", dividend_type="front")
        assert dao.calls[0][1]["dividend_type"] == 1

    def test_run_src_maps_kind(self):
        dao = FakeDao([{"ErrorId": "0"}])
        FormulaService(dao).run_src(formula_src="UP3:UPNDAY(CLOSE,3);",
                                    stock_list=["000001.SZ"], kind="xg")
        params = dao.calls[0][1]
        assert dao.calls[0][0] == "formula_by_src"
        assert params["formula_type"] == 1

    def test_list_and_info(self):
        dao = FakeDao([{"ErrorId": "0"}, {"ErrorId": "0"}])
        svc = FormulaService(dao)
        svc.list_formulas(kind="xg")
        svc.formula_info(formula_code="MACD", kind="zb")
        assert dao.calls[0] == ("formula_get_all", {"formula_type": 1})
        assert dao.calls[1] == ("formula_get_info", {"formula_type": 0, "formula_code": "MACD"})


class TestValidators:
    def test_formula_kind(self):
        assert V.formula_kind("ZB") == "zb"
        with pytest.raises(ParamError):
            V.formula_kind("xx")

    def test_formula_arg(self):
        assert V.formula_arg("12,26,9") == "12,26,9"
        assert V.formula_arg("") == ""
        with pytest.raises(ParamError):
            V.formula_arg("12,abc")

    def test_xsflag(self):
        assert V.xsflag(-1) == -1
        assert V.xsflag(8) == 8
        with pytest.raises(ParamError):
            V.xsflag(9)

    def test_scan_limit_removed(self):
        # 500 只上限不再由 Controller 硬拒（Service 自动分批），校验器已删除
        assert not hasattr(V, "scan_stock_limit")


@pytest.fixture
def fake_dao(monkeypatch):
    class FakeCliDao:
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
        dao = FakeCliDao(holder["responses"])
        holder["dao"] = dao
        return dao

    monkeypatch.setattr("tdxcli.controller.formula.make_dao", _factory)
    holder["factory"] = _factory
    return holder


class TestFormulaCli:
    def test_indicator_exit_0_and_warmup_in_title(self, fake_dao, monkeypatch):
        monkeypatch.setenv("TDXCLI_CONFIG_DIR", "/tmp/tdxcli-test-cfg")
        fake_dao["responses"] = [{"ErrorId": "0"}, {"ErrorId": "0", "Value": {"DIF": [1.0]}}]
        result = runner.invoke(app, ["formula", "indicator", "macd", "688318.SH",
                                     "--args", "12,26,9"])
        assert exit_code(result) == 0
        assert [c[0] for c in fake_dao["dao"].calls] == ["formula_set_data_info", "formula_zb"]
        # rich 窄终端会把长标题折行并引入空格，比较时去掉全部空白
        assert "预热250" in re.sub(r"\s", "", result.output)

    def test_indicator_bad_args_exit_2(self, fake_dao):
        result = runner.invoke(app, ["formula", "indicator", "MACD", "688318.SH",
                                     "--args", "12,x"])
        assert exit_code(result) == 2

    def test_scan_over_500_auto_batches(self, fake_dao):
        # 501 只 → 自动分 2 批调用并合并，不再硬拒
        codes = [f"6000{i:02d}.SH" for i in range(1, 502)]
        fake_dao["responses"] = [
            {"ErrorId": "0", codes[0]: {"UP3": ["1"]}},
            {"ErrorId": "0", codes[500]: {"UP3": ["0"]}},
        ]
        result = runner.invoke(app, ["formula", "scan", "UPN", *codes,
                                     "--args", "3", "--kind", "xg"])
        assert exit_code(result) == 0
        assert len(fake_dao["dao"].calls) == 2
        assert len(fake_dao["dao"].calls[0][1]["stock_list"]) == 500
        assert len(fake_dao["dao"].calls[1][1]["stock_list"]) == 1

    def test_scan_ok(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0", "000001.SZ": {"UP3": ["1"]}}]
        result = runner.invoke(app, ["formula", "scan", "upn", "000001.SZ",
                                     "--args", "3", "--kind", "xg", "--count", "5"])
        assert exit_code(result) == 0
        method, params = fake_dao["dao"].calls[0]
        assert method == "formula_process_mul_xg"
        assert params["formula_name"] == "UPN"  # 大写归一

    def test_info_mock(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0", "acCode": "MACD", "ParaNum": 3}]
        result = runner.invoke(app, ["formula", "info", "macd"])
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0] == ("formula_get_info",
                                            {"formula_type": 0, "formula_code": "MACD"})
