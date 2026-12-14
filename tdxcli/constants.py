"""tdx 平台常量（依据 docs/11_常量枚举）与 tdxcli 自身约束常量。"""

# K 线周期（tqcenter 本地模式有效值；5s/fst/auc 等仅云端公式有效，不收录）
PERIODS = ("1m", "5m", "15m", "30m", "1h", "1d", "1w", "1mon", "1q", "1y")

# 复权类型（docs/11 dividend_type）
DIVIDEND_TYPES = ("none", "front", "back", "front_ratio", "back_ratio")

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

# Service 分页聚合护栏：单次命令最多合并的股票分页数（HTTP 每页默认 100 只）
MAX_STOCK_PAGES = 50
