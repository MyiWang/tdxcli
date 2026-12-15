"""Phase 4 交易只读查询测试：两步编排 / 句柄校验 / CLI / 下单红线。"""

import pytest
from typer.testing import CliRunner

from tdxcli.app import app
from tdxcli.exceptions import TdxBusinessError, TdxcliError
from tdxcli.service.trade_service import TradeService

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


class TestTradeService:
    def test_two_step_flow_asset(self):
        dao = FakeDao([123456, {"ErrorId": "0", "TotalAsset": "100000"}])
        out = TradeService(dao).query(kind="asset", account="80012873")
        assert [c[0] for c in dao.calls] == ["stock_account", "query_stock_asset"]
        assert dao.calls[0][1] == {"account": "80012873", "account_type": "STOCK"}
        assert dao.calls[1][1] == {"account_id": 123456}
        assert out["TotalAsset"] == "100000"

    def test_orders_flow_with_filters(self):
        dao = FakeDao([123456, {"ErrorId": "0"}])
        TradeService(dao).query(kind="orders", account="80012873",
                                stock_code="688318.SH", cancelable_only=True)
        assert dao.calls[1][1] == {"account_id": 123456,
                                   "stock_code": "688318.SH", "cancelable_only": True}

    def test_history_flow(self):
        dao = FakeDao([123456, {"ErrorId": "0"}])
        TradeService(dao).query(kind="history", account="80012873")
        assert dao.calls[1][1] == {"account_id": 123456, "stock_code": ""}

    def test_invalid_handle_raises_business_error(self):
        dao = FakeDao([-1])
        with pytest.raises(TdxBusinessError) as exc:
            TradeService(dao).query(kind="asset", account="nope")
        assert exc.value.exit_code == 1
        assert len(dao.calls) == 1  # 句柄无效不再发起查询

    def test_weird_handle_raises(self):
        dao = FakeDao([{"ErrorId": "0"}])
        with pytest.raises(TdxBusinessError):
            TradeService(dao).query(kind="asset", account="x")

    def test_not_logged_in_dict_raises(self):
        # 实测 HTTP 通道：未登录时句柄接口返回 dict 错误
        dao = FakeDao([{"Error": "资金账户未登录或不存在。", "ErrorId": "9"}])
        with pytest.raises(TdxBusinessError) as exc:
            TradeService(dao).query(kind="asset", account="80012873")
        assert "未登录" in str(exc.value)
        assert len(dao.calls) == 1

    def test_no_order_methods_exposed(self):
        # 红线：不下单——公开方法与查询映射中不存在下单/撤单编排
        assert set(TradeService.KINDS.values()) == {
            "query_stock_asset", "query_stock_orders",
            "query_stock_positions", "query_history_trade",
        }
        public = [m for m in dir(TradeService) if not m.startswith("_")]
        assert not any("order_stock" in m or "cancel" in m for m in public)


class TestTradeCli:
    @pytest.fixture
    def fake_dao(self, monkeypatch):
        holder = {}

        def _factory(channel=None, url=None, timeout=None):
            dao = FakeDao(holder["responses"])
            holder["dao"] = dao
            return dao

        monkeypatch.setattr("tdxcli.controller.trade.make_dao", _factory)
        holder["responses"] = []
        return holder

    def test_query_asset(self, fake_dao):
        fake_dao["responses"] = [123456, {"ErrorId": "0", "TotalAsset": "100000"}]
        result = runner.invoke(app, ["trade", "query", "asset", "--account", "80012873"])
        assert exit_code(result) == 0
        assert [c[0] for c in fake_dao["dao"].calls] == ["stock_account", "query_stock_asset"]

    def test_unknown_kind_exit_2(self, fake_dao):
        result = runner.invoke(app, ["trade", "query", "order_stock", "--account", "1"])
        assert exit_code(result) == 2

    def test_bad_account_type_exit_2(self, fake_dao):
        result = runner.invoke(app, ["trade", "query", "asset",
                                     "--account", "1", "--account-type", "MARS"])
        assert exit_code(result) == 2

    def test_bad_code_filter_exit_2(self, fake_dao):
        result = runner.invoke(app, ["trade", "query", "orders",
                                     "--account", "1", "--code", "688318"])
        assert exit_code(result) == 2

    def test_invalid_handle_exit_1(self, fake_dao):
        fake_dao["responses"] = [-1]
        result = runner.invoke(app, ["trade", "query", "asset", "--account", "80012873"])
        assert exit_code(result) == 1
