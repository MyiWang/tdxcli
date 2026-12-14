"""DAO 层测试：工厂选择、HTTP 通道（mock transport）、tqcenter 路径防御。"""

import json

import httpx
import pytest

from tdxcli import config as cfg
from tdxcli.dao.factory import create_dao
from tdxcli.dao.http_rpc import HttpRpcDao
from tdxcli.dao.tqcenter_client import TqcenterDao
from tdxcli.exceptions import ParamError, RpcConnectionError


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
