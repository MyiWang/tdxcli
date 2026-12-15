"""通道 2：Python import tqcenter（依据 docs/01~09 固定骨架）。

懒加载：首次 post() 时把配置路径插入 sys.path、import tqcenter、调
tq.initialize(__file__)（文档约束：同文件进程内只能调用一次），之后
getattr(tq, method)(**params) 分发；进程退出时 atexit 调 tq.close()。
CLI 每命令一个进程，天然规避「带 initialize 的脚本不能并行双开」限制。
"""

import atexit
import contextlib
import importlib
import os
import sys

from ..capabilities import extract_version
from ..exceptions import ParamError, RpcConnectionError


@contextlib.contextmanager
def _stdout_to_stderr():
    """把 tqcenter 在初始化、方法调用、关闭期间的 stdout 打印改道到 stderr。

    tqcenter 会向 stdout 写日志和告警：初始化/关闭时的「TQ数据接口初始化成功…」「TQ数据连接已关闭」，
    方法执行中的「获取可转债信息异常」等。它们混进 JSON 输出后管道解析失败，违反「stdout 只有数据」
    的输出纪律。Python 层（sys.stdout）和文件描述符层（底层直接写 fd 1）各改道一次，两层互为保险；
    fd 改道失败（如 stderr 不可用）时保持原样，不影响取数。
    """
    try:
        sys.stdout.flush()  # 先把已有数据落到真正的 stdout，避免改道期间被冲到 stderr
    except (OSError, ValueError):
        pass
    with contextlib.redirect_stdout(sys.stderr), _fd_stdout_to_stderr():
        yield


@contextlib.contextmanager
def _fd_stdout_to_stderr():
    """fd 层改道：把 1 号描述符指向 2 号，结束后恢复。"""
    try:
        saved = os.dup(1)
    except (OSError, ValueError):
        yield
        return
    try:
        os.dup2(2, 1)
    except OSError:
        os.close(saved)
        yield
        return
    try:
        yield
    finally:
        os.dup2(saved, 1)
        os.close(saved)


def module_version(path: str) -> str | None:
    """不经 initialize 直接问 tqcenter 模块的 get_version；失败返回 None，绝不抛错。

    HTTP 通道的版本兜底：tqcenter.py 与 HTTP 网关随同一客户端打包发布，模块版本
    即网关版本。文档明确 get_version「可在 initialize 之前调用」，故只 import 模块
    并调用该方法，不建会话、不 initialize、不注册 atexit；tqcenter 源码内部怎么改
    版本实现都无所谓，走的一直是官方方法。路径无效/导入失败（依赖缺失等）按版本
    未知处理。
    """
    if not path or not os.path.isdir(path) or not os.path.isfile(os.path.join(path, "tqcenter.py")):
        return None
    if path not in sys.path:
        sys.path.insert(0, path)
    try:
        with _stdout_to_stderr():  # import 与方法调用期间 tqcenter 都可能往 stdout 打日志
            module = importlib.import_module("tqcenter")
            tq = getattr(module, "tq", None)
            fn = getattr(tq, "get_version", None) if tq is not None else None
            if not callable(fn):
                return None
            raw = fn()
        return extract_version(raw)
    except Exception:  # noqa: BLE001 - 兜底查询失败一律按版本未知处理，不影响取数
        return None


class TqcenterDao:
    """把 tqcenter Python 包封装成 Dao。"""

    def __init__(self, path: str):
        self._path = path
        self._tq = None
        self._version: str | None = None
        self._version_queried = False

    def post(self, method: str, params: dict) -> object:
        tq = self._ensure()
        fn = getattr(tq, method, None)
        if fn is None or not callable(fn):
            raise ParamError(f"tqcenter 中不存在方法: {method}（可先 call get_version 验证通道）")
        try:
            with _stdout_to_stderr():  # 方法执行中 tqcenter 也可能往 stdout 打告警
                return fn(**params)
        except TypeError as exc:
            raise ParamError(f"参数与 {method} 签名不匹配: {exc}") from exc

    def client_version(self) -> str | None:
        """tqcenter 版本号（如 '1.3.6'）；查询失败返回 None，绝不抛错。

        老客户端可能没有 get_version 方法（或初始化失败）——预检失败不能阻断取数。
        每 DAO 实例至多真实查询一次。
        """
        if not self._version_queried:
            self._version_queried = True
            try:
                self._version = extract_version(self.post("get_version", {}))
            except Exception:  # noqa: BLE001 - 预检容错：方法缺失/通道失败都按未知处理
                self._version = None
        return self._version

    def close(self) -> None:
        if self._tq is None:
            return
        try:
            with _stdout_to_stderr():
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
            with _stdout_to_stderr():
                module = importlib.import_module("tqcenter")
                tq = getattr(module, "tq", None)
                if tq is None:
                    raise RpcConnectionError("tqcenter 模块中没有 tq 对象")
                res = tq.initialize(__file__)
        except ImportError as exc:
            raise RpcConnectionError(f"导入 tqcenter 失败: {exc}") from exc
        except RpcConnectionError:
            raise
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
