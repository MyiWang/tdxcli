"""DAO 层测试：工厂选择、HTTP 通道（mock transport）、tqcenter 路径防御。"""

import json
import os

import httpx
import pytest

from tdxcli import config as cfg
from tdxcli.dao.factory import create_dao
from tdxcli.dao.http_rpc import HttpRpcDao
from tdxcli.dao.tqcenter_client import TqcenterDao
from tdxcli.exceptions import ParamError, RpcConnectionError


# get_divid_factors 的列式响应（网关实测形状；无论 start_time/end_time 传什么都回全量）
DIVID_ROWS = {
    "ErrorId": "0",
    "Date": ["20020725", "20240619", "20241220", "20250626"],
    "Type": ["1", "1", "1", "1"],
    "Value": [["6.00", "0.00", "1.00", "0.00"], ["308.76", "0.00", "0.00", "0.00"],
              ["238.82", "0.00", "0.00", "0.00"], ["276.73", "0.00", "0.00", "0.00"]],
}


@pytest.fixture(autouse=True)
def isolated_config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("TDXCLI_CONFIG_DIR", str(tmp_path / "cfg"))


class TestFactory:
    def test_default_http(self):
        dao = create_dao()
        assert isinstance(dao, HttpRpcDao)
        assert dao._url == cfg.DEFAULTS["http.url"]

    def test_channel_override(self):
        dao = create_dao(channel="tqcenter")
        assert isinstance(dao, TqcenterDao)

    def test_url_timeout_override(self):
        dao = create_dao(url="http://10.0.0.1:1/", timeout=2.5)
        assert dao._url == "http://10.0.0.1:1/"
        assert dao._timeout == 2.5

    def test_unknown_channel(self):
        with pytest.raises(ParamError):
            create_dao(channel="grpc")


class TestHttpRpcDao:
    @staticmethod
    def _dao(handler) -> HttpRpcDao:
        return HttpRpcDao(url="http://mock/", transport=httpx.MockTransport(handler))

    def test_post_returns_result_envelope(self):
        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            assert body == {"id": 1, "method": "get_trading_dates", "params": {"count": 5}}
            return httpx.Response(200, json={"id": body["id"], "result": {"ErrorId": "0", "Date": ["20260101"]}})

        raw = self._dao(handler).post("get_trading_dates", {"count": 5})
        assert raw == {"ErrorId": "0", "Date": ["20260101"]}

    def test_post_without_result_key_returns_raw(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"ErrorId": "0"})

        assert self._dao(handler).post("x", {}) == {"ErrorId": "0"}

    def test_protocol_error_envelope_passes_through(self):
        # 协议错误信封是 rawdata 的一部分，由 Service 层翻译（见 test_service）
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"id": 1, "error": {"code": -32601, "message": "MCP不支持该tqcenter方法名"}})

        raw = self._dao(handler).post("get_version", {})
        assert raw["error"]["code"] == -32601

    def test_http_500_raises_connection_error(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(500, text="boom")

        with pytest.raises(RpcConnectionError):
            self._dao(handler).post("x", {})

    def test_transport_error_raises_connection_error(self):
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("refused")

        with pytest.raises(RpcConnectionError):
            self._dao(handler).post("x", {})

    def test_invalid_json_raises_connection_error(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text="not-json{")

        with pytest.raises(RpcConnectionError):
            self._dao(handler).post("x", {})

    def test_ids_increment(self):
        seen = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(json.loads(request.content)["id"])
            return httpx.Response(200, json={"id": seen[-1], "result": {}})

        dao = self._dao(handler)
        dao.post("a", {})
        dao.post("b", {})
        assert seen == [1, 2]

    def test_finance_methods_send_table_list(self):
        # HTTP 网关的财务族方法读 table_list（实测 ErrorId=10 "json has no table_list"）
        seen = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            seen.append(body["params"])
            return httpx.Response(200, json={"id": body["id"], "result": {"ErrorId": "0"}})

        dao = self._dao(handler)
        dao.post("get_gpjy_value", {"stock_list": ["688318.SH"], "field_list": ["GP01"]})
        dao.post("get_market_data", {"stock_list": ["688318.SH"], "field_list": ["Close"]})
        dao.post("get_scjy_value", {"start_time": "", "end_time": ""})
        assert seen[0]["table_list"] == ["GP01"] and seen[0]["field_list"] == ["GP01"]
        assert "table_list" not in seen[1]  # 非财务族方法不改参数
        assert "table_list" not in seen[2]  # 没传 field_list 也不凭空加

    @staticmethod
    def _divid_dao(sent=None, result=DIVID_ROWS) -> HttpRpcDao:
        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            if sent is not None:
                sent.append(body["params"])
            return httpx.Response(200, json={"id": body["id"], "result": result})

        return HttpRpcDao(url="http://mock/", transport=httpx.MockTransport(handler))

    def test_divid_factors_filtered_by_date_range(self):
        # issue #3：网关忽略 start_time/end_time，DAO 取回后按 Date 列过滤（两端闭区间），
        # 与 Date 等长的并列数组同步截取，其余键原样保留
        sent = []
        raw = self._divid_dao(sent).post("get_divid_factors", {
            "stock_code": "600519.SH", "start_time": "20240101", "end_time": "20241231"})
        assert sent == [{"stock_code": "600519.SH", "start_time": "20240101", "end_time": "20241231"}]
        assert raw == {
            "ErrorId": "0",
            "Date": ["20240619", "20241220"],
            "Type": ["1", "1"],
            "Value": [["308.76", "0.00", "0.00", "0.00"], ["238.82", "0.00", "0.00", "0.00"]],
        }

    def test_divid_factors_bounds_inclusive_and_open_ended(self):
        # 与 tqcenter 通道实测语义一致：两端闭区间；只给一侧则另一侧不限制
        def dates(**params):
            return self._divid_dao().post(
                "get_divid_factors", {"stock_code": "600519.SH", **params})["Date"]

        assert dates(start_time="20240619", end_time="20240619") == ["20240619"]
        assert dates(start_time="20240620", end_time="20241220") == ["20241220"]
        assert dates(start_time="20241221", end_time="") == ["20250626"]
        assert dates(start_time="", end_time="20230701") == ["20020725"]
        assert dates(start_time=20240101, end_time=20241231) == ["20240619", "20241220"]  # -p 传进来的是 int

    def test_divid_factors_empty_range_keeps_shape(self):
        raw = self._divid_dao().post("get_divid_factors", {
            "stock_code": "600519.SH", "start_time": "20300101", "end_time": "20301231"})
        assert raw == {"ErrorId": "0", "Date": [], "Type": [], "Value": []}

    def test_divid_factors_without_range_untouched(self):
        raw = self._divid_dao().post("get_divid_factors", {"stock_code": "600519.SH"})
        assert raw == DIVID_ROWS

    def test_divid_factors_gateway_error_untouched(self):
        # 日期格式非法时网关自己报错（ErrorId=3），交给 Service 翻译，DAO 不碰
        err = {"ErrorId": "3", "Msg": "start_time/end_time error"}
        raw = self._divid_dao(result=err).post("get_divid_factors", {
            "stock_code": "600519.SH", "start_time": "2024", "end_time": ""})
        assert raw == err

    def test_divid_factors_without_envelope_still_filtered(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json=DIVID_ROWS)

        dao = HttpRpcDao(url="http://mock/", transport=httpx.MockTransport(handler))
        raw = dao.post("get_divid_factors", {"stock_code": "600519.SH", "start_time": "20250101", "end_time": ""})
        assert raw["Date"] == ["20250626"]

    def test_date_filter_only_for_divid_factors(self):
        # 其他方法带日期参数时响应原样返回：get_market_data 自己会按日期取数
        seen = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            seen.append(body["method"])
            return httpx.Response(200, json={"id": body["id"], "result": DIVID_ROWS})

        dao = HttpRpcDao(url="http://mock/", transport=httpx.MockTransport(handler))
        raw = dao.post("get_market_data", {"stock_list": ["600519.SH"], "start_time": "20240101", "end_time": "20241231"})
        assert raw == DIVID_ROWS
        assert seen == ["get_market_data"]

    def test_divid_factors_odd_shapes_untouched(self):
        for odd in ({"ErrorId": "0"}, {"ErrorId": "0", "Date": "20240619", "Value": []}, ["x"], None):
            assert self._divid_dao(result=odd).post(
                "get_divid_factors", {"stock_code": "600519.SH", "start_time": "20240101", "end_time": ""}) == odd


class TestTqcenterStdout:
    """tqcenter 在初始化/关闭时的 stdout 日志必须改道 stderr，保证 stdout 只有数据。"""

    @staticmethod
    def _dao_with_fake_tqcenter(tmp_path, monkeypatch) -> TqcenterDao:
        import types

        (tmp_path / "tqcenter.py").write_text("", encoding="utf-8")

        class _Tq:
            def initialize(self, _file):
                print("TQ数据接口初始化成功")              # 走 sys.stdout
                os.write(1, "TQ数据接口初始化成功(fd)\n".encode())  # 底层直接写 fd 1
                return {"ErrorId": "0"}

            def close(self):
                os.write(1, "TQ数据连接已关闭\n".encode())

            def get_trading_dates(self, **params):
                return ["20261211"]

            def noisy_method(self, **params):
                # 实测 tqcenter 在方法执行中也会往 stdout 打告警（如「获取可转债信息异常」）
                print("获取可转债信息异常")
                return {}

        module = types.ModuleType("tqcenter")
        module.tq = _Tq()
        monkeypatch.setattr("tdxcli.dao.tqcenter_client.importlib.import_module",
                            lambda name: module)
        return TqcenterDao(str(tmp_path))

    def test_stdout_stays_clean(self, tmp_path, monkeypatch, capfd):
        dao = self._dao_with_fake_tqcenter(tmp_path, monkeypatch)
        assert dao.post("get_trading_dates", {"count": 1}) == ["20261211"]
        dao.close()
        out, err = capfd.readouterr()
        assert out == ""  # 取数结果由 View 渲染，DAO 自身不往 stdout 写任何东西
        assert "初始化成功(fd)" in err and "连接已关闭" in err

    def test_python_level_print_also_redirected(self, tmp_path, monkeypatch, capsys):
        # 走 sys.stdout 的打印同样不得出现在 stdout
        dao = self._dao_with_fake_tqcenter(tmp_path, monkeypatch)
        dao.post("get_trading_dates", {"count": 1})
        dao.close()
        out, err = capsys.readouterr()
        assert out == ""
        assert "TQ数据接口初始化成功\n" in err

    def test_stdout_restored_after_close(self, tmp_path, monkeypatch, capfd):
        dao = self._dao_with_fake_tqcenter(tmp_path, monkeypatch)
        dao.post("get_trading_dates", {"count": 1})
        dao.close()
        capfd.readouterr()
        os.write(1, "after\n".encode())
        out, err = capfd.readouterr()
        assert out == "after\n" and err == ""

    def test_prints_during_method_call_redirected(self, tmp_path, monkeypatch, capfd):
        dao = self._dao_with_fake_tqcenter(tmp_path, monkeypatch)
        assert dao.post("noisy_method", {}) == {}
        dao.close()
        out, err = capfd.readouterr()
        assert out == ""
        assert "获取可转债信息异常" in err
