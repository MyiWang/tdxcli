"""DAO 层统一接口。

约定：
- post() 返回 tdx 原始数据（rawdata），零加工，直接交给 Service；
- 通道怪癖的适配留在 DAO 内部，不让 Service 感知通道：请求侧的参数名差异
  （财务族 table_list）与响应侧的缺省行为（get_divid_factors 的日期过滤）都在
  HttpRpcDao 里补齐，对上表现为「同一组参数、两个通道返回同一范围」；
- 传输层失败抛 RpcConnectionError；方法不存在/签名不匹配抛 ParamError；
- 业务语义（ErrorId != '0' 以数据形式返回）不属于 DAO，由 Service 层翻译；
- client_version() 供 Service 能力预检（见 tdxcli/capabilities.py），查不到返回 None、
  绝不抛错——预检失败不能影响取数。
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class Dao(Protocol):
    def post(self, method: str, params: dict) -> object:
        """调用一个 tdx 方法，返回 rawdata。"""
        ...

    def client_version(self) -> str | None:
        """客户端 tqcenter 版本号（如 '1.3.6'）；通道不支持或查询失败返回 None。

        实现应自带缓存（每 DAO 实例至多真实查询一次）。
        """
        ...

    def close(self) -> None:
        """释放通道资源（HTTP 连接 / tq 会话）。"""
        ...
