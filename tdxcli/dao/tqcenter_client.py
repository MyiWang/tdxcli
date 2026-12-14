"""通道 2：Python import tqcenter（依据 docs/01~09 固定骨架）。

懒加载：首次 post() 时把配置路径插入 sys.path、import tqcenter、调
tq.initialize(__file__)（文档约束：同文件进程内只能调用一次），之后
getattr(tq, method)(**params) 分发；进程退出时 atexit 调 tq.close()。
CLI 每命令一个进程，天然规避「带 initialize 的脚本不能并行双开」限制。
"""

import atexit
import importlib
import os
import sys

from ..exceptions import ParamError, RpcConnectionError


class TqcenterDao:
    """把 tqcenter Python 包封装成 Dao。"""

    def __init__(self, path: str):
        self._path = path
        self._tq = None

    def post(self, method: str, params: dict) -> object:
        tq = self._ensure()
        fn = getattr(tq, method, None)
        if fn is None or not callable(fn):
            raise ParamError(f"tqcenter 中不存在方法: {method}（可先 call get_version 验证通道）")
        try:
            return fn(**params)
        except TypeError as exc:
            raise ParamError(f"参数与 {method} 签名不匹配: {exc}") from exc

    def close(self) -> None:
        if self._tq is None:
            return
        try:
            self._tq.close()
        except Exception:  # noqa: BLE001 - 退出清理不抛错
            pass
        self._tq = None

    # ---------------------------------------------------------------- 内部

    def _ensure(self):
        if self._tq is not None:
            return self._tq

        path = self._path
        if not path:
            raise RpcConnectionError(
                "tqcenter 通道未配置客户端路径，请执行: "
                "tdxcli config set tqcenter.path <客户端目录>/PYPlugins/user"
            )
        if not os.path.isdir(path):
            raise RpcConnectionError(f"tqcenter 路径不存在: {path}")
        if not os.path.isfile(os.path.join(path, "tqcenter.py")):
            raise RpcConnectionError(f"路径下未找到 tqcenter.py: {path}")
        if path not in sys.path:
            sys.path.insert(0, path)
        try:
            module = importlib.import_module("tqcenter")
        except ImportError as exc:
            raise RpcConnectionError(f"导入 tqcenter 失败: {exc}") from exc

        tq = getattr(module, "tq", None)
        if tq is None:
            raise RpcConnectionError("tqcenter 模块中没有 tq 对象")
        try:
            res = tq.initialize(__file__)
        except Exception as exc:  # noqa: BLE001 - 初始化失败一律按连接失败处理
            raise RpcConnectionError(f"tq.initialize 失败（同文件不能多次/并行初始化）: {exc}") from exc
        # 文档：第二次 initialize「会提示错误」——可能以数据形式返回，这里两种都防
        if isinstance(res, dict):
            error_id = res.get("ErrorId")
            if error_id not in (None, "0", 0):
                raise RpcConnectionError(f"tq.initialize 失败: {res}")

        self._tq = tq
        atexit.register(self.close)
        return tq
