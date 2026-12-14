"""tdxcli 分层异常体系与退出码约定。

退出码：
    0  成功
    1  TdxBusinessError    tdx 返回业务错误（rawdata 中 ErrorId != '0'），由 Service 层翻译
    2  ParamError          请求本身不合法（Controller 校验失败 / 方法不存在 / 参数与签名不匹配）
    3  RpcConnectionError  无法连接数据源（HTTP 不可达 / tqcenter 路径、导入或初始化失败）
"""

EXIT_OK = 0
EXIT_BUSINESS = 1
EXIT_PARAM = 2
EXIT_CONNECTION = 3


class TdxcliError(Exception):
    """所有 tdxcli 可预期错误的基类，携带进程退出码。"""

    exit_code = EXIT_BUSINESS

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ParamError(TdxcliError):
    """请求本身不合法：参数缺失、格式错误、枚举越界、方法/签名不匹配等。"""

    exit_code = EXIT_PARAM


class TdxBusinessError(TdxcliError):
    """tdx 以数据形式返回的业务错误（ErrorId != '0'）。"""

    exit_code = EXIT_BUSINESS

    def __init__(self, message: str, error_id: str = "", raw=None):
        super().__init__(message)
        self.error_id = error_id
        self.raw = raw if raw is not None else {}


class RpcConnectionError(TdxcliError):
    """无法连接数据源：HTTP 服务不可达，或 tqcenter 路径/导入/初始化失败。"""

    exit_code = EXIT_CONNECTION
