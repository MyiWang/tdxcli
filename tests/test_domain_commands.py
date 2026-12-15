"""Phase 3 域命令测试：finance / sector / etf 的 Service 映射与 CLI。"""

import pytest
from typer.testing import CliRunner

from tdxcli.app import app
from tdxcli.exceptions import ParamError, TdxcliError
from tdxcli.service.etf_service import EtfService
from tdxcli.service.finance_service import FinanceService
from tdxcli.service.sector_service import SectorService

runner = CliRunner()


def exit_code(result) -> int:
    exc = result.exception
    if isinstance(exc, SystemExit):
        return exc.code if isinstance(exc.code, int) else 0
    if isinstance(exc, TdxcliError):
        return exc.exit_code
    return result.exit_code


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


class TestFinanceService:
    def test_kind_dispatch(self):
        dao = FakeDao([{"ErrorId": "0"}])
        FinanceService(dao).query(kind="gpjy", stock_list=["688318.SH"], start_time="20260101")
        method, params = dao.calls[0]
        assert method == "get_gpjy_value"
        assert params["stock_list"] == ["688318.SH"]
        assert params["start_time"] == "20260101"

    def test_scjy_has_no_stock_list(self):
        dao = FakeDao([{"ErrorId": "0"}])
        FinanceService(dao).query(kind="scjy", field_list=["SC1"])
        method, params = dao.calls[0]
        assert method == "get_scjy_value"
        assert "stock_list" not in params

    def test_financial_report_type(self):
        dao = FakeDao([{"ErrorId": "0"}])
        FinanceService(dao).query(kind="financial", stock_list=["688318.SH"])
        assert dao.calls[0][1]["report_type"] == "report_time"


class TestSectorService:
    def test_stock_list(self):
        dao = FakeDao([{"ErrorId": "0"}])
        SectorService(dao).stock_list(market="5", list_type=1)
        assert dao.calls[0] == ("get_stock_list", {"market": "5", "list_type": 1})

    def test_sector_list_ds(self):
        dao = FakeDao([{"ErrorId": "0"}])
        SectorService(dao).sector_list(ds=True)
        assert dao.calls[0][0] == "get_sector_list_ds"

    def test_members(self):
        dao = FakeDao([{"ErrorId": "0"}])
        SectorService(dao).members(block_code="881355")
        assert dao.calls[0][0] == "get_stock_list_in_sector"
        assert dao.calls[0][1]["block_code"] == "881355"


class TestEtfService:
    def test_trackzs(self):
        dao = FakeDao([{"ErrorId": "0"}])
        EtfService(dao).trackzs(zs_code="000016.SH")
        assert dao.calls[0] == ("get_trackzs_etf_info", {"zs_code": "000016.SH"})

    def test_kzz_all(self):
        dao = FakeDao([{"ErrorId": "0"}])
        EtfService(dao).kzz()
        assert dao.calls[0] == ("get_kzz_info", {"stock_code": "", "field_list": []})


class TestCli:
    @pytest.fixture
    def fake_dao(self, monkeypatch):
        holder = {}

        def _factory(module_path):
            def _make(channel=None, url=None, timeout=None):
                dao = FakeDao(holder["responses"])
                holder["dao"] = dao
                return dao
            return _make

        for mod in ("tdxcli.controller.finance", "tdxcli.controller.sector", "tdxcli.controller.etf"):
            monkeypatch.setattr(f"{mod}.make_dao", _factory(mod))
        holder["responses"] = []
        return holder

    def test_finance_query_dispatch(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0", "Value": {"FN1": ["1.2"]}}]
        result = runner.invoke(app, ["finance", "query", "gp-one", "688318.SH",
                                     "--fields", "FN1"])
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0][0] == "get_gp_one_data"

    def test_finance_scjy_rejects_codes(self, fake_dao):
        result = runner.invoke(app, ["finance", "query", "scjy", "688318.SH"])
        assert exit_code(result) == 2

    def test_finance_unknown_kind_exit_2(self, fake_dao):
        result = runner.invoke(app, ["finance", "query", "nope"])
        assert exit_code(result) == 2

    def test_sector_stocks(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0", "Value": [["688318.SH", "财富趋势"]]}]
        result = runner.invoke(app, ["sector", "stocks", "--market", "5"])
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0][1]["market"] == "5"

    def test_sector_stocks_bad_market_exit_2(self, fake_dao):
        result = runner.invoke(app, ["sector", "stocks", "--market", "all"])
        assert exit_code(result) == 2

    def test_sector_members(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0"}]
        result = runner.invoke(app, ["sector", "members", "881355"])
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0][0] == "get_stock_list_in_sector"

    def test_etf_trackzs(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0"}]
        result = runner.invoke(app, ["etf", "trackzs", "000016.SH"])
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0][0] == "get_trackzs_etf_info"

    def test_etf_kzz_requires_code(self, fake_dao):
        result = runner.invoke(app, ["etf", "kzz"])
        assert exit_code(result) == 2  # 代码必填

    def test_finance_scjy_requires_fields(self, fake_dao):
        result = runner.invoke(app, ["finance", "query", "scjy"])
        assert exit_code(result) == 2  # --fields 必填（docs/04/06）
