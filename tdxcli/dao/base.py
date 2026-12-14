"""DAO 层统一接口。

约定：
- post() 返回 tdx 原始数据（rawdata），零加工，直接交给 Service；
- 传输层失败抛 RpcConnectionError；方法不存在/签名不匹配抛 ParamError；
- 业务语义（ErrorId != '0' 以数据形式返回）不属于 DAO，由 Service 层翻译。
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class Dao(Protocol):
    def post(self, method: str, params: dict) -> object:
        """调用一个 tdx 方法，返回 rawdata。"""
        ...

    def close(self) -> None:
        """释放通道资源（HTTP 连接 / tq 会话）。"""
        ...
