# 数据能力索引：用户想要什么数据 → 用哪个命令

**选路径的原则：能直接取数就不要自算。** 本表按用户的问题组织；先查这里，
确定命令后再决定是否需要读字段字典（finance 字段表见 references/finance/）。

## 行情/涨跌类

| 用户想要 | 命令与字段 | 备注 |
|---|---|---|
| 现价/五档盘口/内外盘 | `market snapshot` | 单只也可用 |
| 当日涨跌幅 | `market more-info` → ZAF | 快照无涨幅字段 |
| 多周期涨幅（5/10/20/30/60日、年初至今、一年来、本月） | `market more-info` → ZAFPre5/ZAFPre20/ZAFYear/ZAFPreMyMonth/ZAFPreOneYear | 无需自算 |
| **52 周最高/最低** | `market more-info` → **HisHigh / HisLow** | ⭐ 高频需求，勿用 K 线自算 |
| 5日均价 | `market more-info` → MA5Value | |
| 历史区间最高/最低（任意日期区间） | `market kline` 后从 High/Low 取极值 | ⚠️ 少数需要自算的场景 |
| 历史走势/K线本身 | `market kline` | |

## 估值/市值类

| 用户想要 | 命令与字段 |
|---|---|
| 动态市盈率 / TTM 市盈率 / 静态市盈率 | `market more-info` → DynaPE / StaticPE_TTM / MorePE |
| 市净率 / 股息率 / 贝塔系数 | `market more-info` → PB_MRQ / DYRatio / BetaValue |
| 总市值 / 流通市值（亿） | `market more-info` → Zsz / Ltsz |
| 总股本 / 流通股本 / B股 / H股（万股） | `market stock-info` → J_zgb / ActiveCapital / J_bg / J_hg |
| 自由流通股本（万） | `market more-info` → FreeLtgb |
| 上市日期 | `market stock-info` → J_start |
| 发行价 | `market more-info` → IPO_Price |
| 所属行业 / 地区 / 行业板块指数代码 | `market stock-info` → rs_hyname / tdx_dyname / blockzscode |

## 涨跌停/连板类

| 用户想要 | 命令与字段 |
|---|---|
| 涨停价 / 跌停价 | `market more-info` → ZTPrice / DTPrice |
| 是否涨停/跌停（实时） | `market more-info` → **FCAmo 判断**（>0 涨停，<0 跌停，文档官方口径） |
| 换手率 / 量比 / 委比 | `market more-info` → fHSL / fLianB / Wtb |
| 连板天 / 几板 / 连涨天数 / 年涨停天数 | `market more-info` → EverZTCount / LastZTHzNum / ConZAFDateNum / YearZTDay |
| 板块涨停家数 / 指数上涨下跌家数 | `market snapshot` → UpHome / DownHome（指数有效）；more-info → ZTGPNum（板块指数） |
| 历史涨跌停日期 | `market more-info` → ZTDate_Recent / DTDate_Recent |

## 重要日期类（都是 more-info 一把取）

最近解禁日 RecentReleaseDate / 最近回购预案日 RecentHGDate / 最近股权激励日 RecentIncentDate /
最近业绩预告日 NoticeDate_Recent / 最近龙虎榜日 TopDate_Recent / 最近停牌日 StopJYDate_Recent /
最近财报公告日 ReportDate / 最近北上大额交易日 RecentGGJYDate

## 公司基本面/资金类

| 用户想要 | 命令与字段 |
|---|---|
| 主营构成 / 安全分 / 亮点 / 形态编号 | `market more-info` → MainBusiness / SafeValue / ShineValue / ShapeValue |
| 扣非净利润 / 研发费用 / 货币资金 / 员工人数 | `market more-info` → KfEarnMoney / RDInputFee / CashZJ / StaffNum |
| 主买净额 / 主力净流入（万元，当日） | `market more-info` → Zjl / Zjl_HB |
| 证券名称 / 是否ST / 是否注册制 / 是否可转债 | `market stock-info` → Name / IsSTGP / IsZCZGP；more-info → IsKzz |
| 专业财务报表科目（资产负债/利润/现金流） | `finance query financial --fields FN...`（字典见 references/finance/financial.md） |
| 日线级资金统计（历史主力净额等） | `call get_exday_data`（docs/03/13） |

## 边界：这些数据没有直接命令

| 需求 | 处置 |
|---|---|
| tick 分笔 / 逐笔委托明细 | tqcenter 模式不支持分笔数据；仅 L2TicNum/L2OrderNum 有统计值 |
| 龙虎榜明细（买卖席位） | 无直接命令，只有 TopDate_Recent 日期 |
| 任意区间高低点（非52周口径） | `market kline` 取数后自算（唯一常见自算场景） |
| 其余未封装能力 | `tdxcli call <method>` 透传（签名查仓库 docs/） |

## 字段筛选技巧

单只查询 130+ 字段全量返回较大，确认目标字段后用 `--fields` 精取：
`tdxcli market more-info 688318.SH --fields HisHigh,HisLow,DynaPE,Zsz`
