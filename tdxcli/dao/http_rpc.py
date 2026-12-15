"""通道 1：HTTP JSON-RPC（依据 docs/10_HTTP方式调用）。

POST {url}，body: {"id": N, "method": "<函数名>", "params": {...}}
响应信封: {"id": N, "result": {...}}，result 即 rawdata。

局域网备注（2026-12-14 实测）：客户端 17709 仅绑定 127.0.0.1；远程访问需
portproxy/SSH 隧道转发后配置自定义 url。

代理备注（2026-12-15 实测）：系统开 TUN/全局代理时，loopback 请求也会被代理
截胡——客户端未监听时本应报"连接拒绝"，却被代理代答成 502，误导诊断。因此
目标为 loopback 时禁用一切代理（trust_env=False），直连才能给出真实错误。
"""

import httpx

from ..exceptions import RpcConnectionError

_LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")

# 财务族方法：HTTP 网关读的参数名是 table_list，而 Python 版签名是 field_list。
# 实测（2026-12-15）：只传 field_list 时网关报 ErrorId=10 "json has no table_list"，
# 五个 kind 全部不可用；补发 table_list 后恢复正常。
_TABLE_LIST_METHODS = frozenset({
    "get_financial_data", "get_financial_data_by_date",
    "get_gpjy_value", "get_gpjy_value_by_date",
    "get_bkjy_value", "get_bkjy_value_by_date",
    "get_scjy_value", "get_scjy_value_by_date",
    "get_gp_one_data",
})


def _is_loopback(url: str) -> bool:
    """URL 的 host 是否指向本机（是则禁用代理，避免 TUN/全局代理截胡）。"""
    try:
        host = httpx.URL(url).host
    except Exception:  # noqa: BLE001 - 解析失败按非 loopback 处理
        return False
    return (host or "").lower() in _LOOPBACK_HOSTS


class HttpRpcDao:
    """把 tdx 的 HTTP JSON-RPC 端点封装成 Dao。"""

    def __init__(self, url: str, timeout: float = 30.0, transport: httpx.BaseTransport | None = None):
        self._url = url
        self._timeout = timeout
        self._transport = transport
        self._trust_env = not _is_loopback(url)
        self._client: httpx.Client | None = None
        self._next_id = 0

    def post(self, method: str, params: dict) -> object:
        self._next_id += 1
        if method in _TABLE_LIST_METHODS and "field_list" in params:
            params = {**params, "table_list": params["field_list"]}
        payload = {"id": self._next_id, "method": method, "params": params}
        client = self._ensure_client()
        try:
            resp = client.post(self._url, json=payload)
        except httpx.HTTPError as exc:
            raise RpcConnectionError(
                f"无法连接 tdx HTTP 服务 {self._url}（请确认通达信客户端已启动）：{exc}"
            ) from exc
        if resp.status_code != 200:
            raise RpcConnectionError(
                f"tdx HTTP 服务返回异常状态 {resp.status_code}: {resp.text[:200]}"
            )
        try:
            data = resp.json()
        except ValueError as exc:
            raise RpcConnectionError(f"tdx HTTP 服务响应不是合法 JSON: {resp.text[:200]}") from exc
        # 信封 {"id": .., "result": ..}；缺 result 键时原样返回（保持 rawdata 语义）
        if isinstance(data, dict) and "result" in data:
            return data["result"]
        return data

    def client_version(self) -> str | None:
        """HTTP 网关白名单没有 get_version（实测返回 -32601 信封），版本未知返回 None。

        因此 HTTP 通道不做版本预检（档位预检不受影响）。
        """
        return None

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def _ensure_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self._timeout, transport=self._transport,
                                        trust_env=self._trust_env)
        return self._client
