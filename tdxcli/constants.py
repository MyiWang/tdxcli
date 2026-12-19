"""tdx 平台常量（依据 docs/11_常量枚举）与 tdxcli 自身约束常量。"""

# K 线周期（tqcenter 本地模式有效值；5s/fst/auc 等仅云端公式有效，不收录）
PERIODS = ("1m", "5m", "15m", "30m", "1h", "1d", "1w", "1mon", "1q", "1y")

# 复权类型（docs/11 dividend_type）
DIVIDEND_TYPES = ("none", "front", "back", "front_ratio", "back_ratio")

# formula 域的复权类型为 int（docs/08：0不复权 1前复权 2后复权；by_src 另支持 3 等比前 4 等比后）
DIVIDEND_TO_INT = {"none": 0, "front": 1, "back": 2, "front_ratio": 3, "back_ratio": 4}

# 公式种类（docs/08 formula_type）
FORMULA_KINDS = {"zb": 0, "xg": 1, "exp": 2}  # 技术指标 / 条件选股 / 专家系统
FORMULA_KIND_NAMES = ("zb", "xg", "exp")

# Service 预热引擎（docs/08 与 docs/14 实战纪律）：
# count 必须 ≥ 公式最大参数周期，递归指标(MACD/KDJ/EMA 等)不建议低于 250
WARMUP_DEFAULT = 250
WARMUP_PARAM_MULTIPLIER = 2  # warmup 地板 = 最大参数 × 2（覆盖慢收敛递归指标）

# 批量公式单次调用股票数上限（docs/08/12：domain=-1 时最多 500 只），超出由 Service 自动分批
MAX_SCAN_BATCH = 500

# 市场后缀（docs/11 市场类型表；Controller 只做格式校验，此处供提示与正则）
MARKET_SUFFIXES = (
    "SZ", "SH", "BJ", "NQ", "SHO", "SZO", "HK", "US", "CSI", "CNI", "SSI",
    "HG", "CFF", "CZC", "DCE", "SHF", "GFE", "INE", "HI", "OF", "SGE",
    "CFFO", "CZCO", "DCEO", "SHFO", "GFEO", "QHZ", "UZ", "IB", "WI",
)

# 数据通道与输出格式
CHANNELS = ("http", "tqcenter")
OUTPUT_FORMATS = ("table", "json", "csv")

# get_market_data 单次返回上限（条），超限需分批（docs/03/02）
MARKET_DATA_MAX_ROWS = 240_000

# Service 分页聚合护栏：合并页数上限 = 请求的股票数（见 BaseService._max_pages），
# 请求参数里没有股票列表可数时才用这个兜底值。
# 不能是固定页数：网关的每页只数随单次数据量自适应（轻请求每页 100 只，300 只全量日线
# 实测每页只有 3 只，stock_page_size 却恒显示 100）；旧的固定 50 页上限让这类请求
# 只取回 150 只，其余静默丢弃。
MAX_STOCK_PAGES_FALLBACK = 50
