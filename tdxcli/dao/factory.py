"""按运行时配置实例化对应通道的 DAO（双通道切换的唯一入口）。"""

from .. import config as cfg
from ..constants import CHANNELS
from ..exceptions import ParamError
from .http_rpc import HttpRpcDao
from .tqcenter_client import TqcenterDao


def create_dao(channel: str | None = None, url: str | None = None,
               timeout: float | None = None):
    """构建当前通道的 Dao。

    优先级：显式参数（CLI 即席选项）> 环境变量 > 配置文件 > 默认值，
    前三者由 cfg.effective() 与调用方参数共同体现。
    """
    entries = cfg.effective()
    ch = channel or entries["channel"].value
    if ch not in CHANNELS:
        raise ParamError(f"未知通道: {ch}，可选: {'/'.join(CHANNELS)}")

    if ch == "http":
        real_url = url or entries["http.url"].value
        real_timeout = timeout if timeout is not None else float(entries["http.timeout"].value)
        return HttpRpcDao(url=real_url, timeout=real_timeout)
    return TqcenterDao(path=str(entries["tqcenter.path"].value))
