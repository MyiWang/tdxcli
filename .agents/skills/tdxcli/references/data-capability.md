# 数据能力索引：用户想要什么数据 → 用哪个命令

**能直接取数就不要自算。** 先在这里找到命令和字段，再读那条命令的参考（references/commands/ 下）确认用法和输出格式。
表里没列的需求按域查透传目录 references/call/，里面有分红送配、新股申购、股本变动、涨跌停历史、批量版接口等方法。

## 行情与涨跌

| 用户想要 | 命令与字段 | 备注 |
|---|---|---|
| 现价、开高低、成交量额、五档盘口、内外盘 | `market snapshot`（字段见 references/fields/snapshot.md） | 全市场约 5500 只也能一次取完 |
| 当日涨跌幅 | `market more-info` → ZAF | 快照没有涨幅字段 |
| 开盘涨幅 | `market more-info` → OpenZAF | |
| 多周期涨幅（5/10/20/30/60 日、年初至今、一年来、本月） | `market more-info` → ZAFPre5 / ZAFPre10 / ZAFPre20 / ZAFPre30 / ZAFPre60 / ZAFYear / ZAFPreOneYear / ZAFPreMyMonth | 不要用 K 线自算 |
| **52 周最高、最低** | `market more-info` → HisHigh / HisLow | 前复权口径；高频需求，不要拉 K 线自算 |
| 上市以来最高、最低 | 没有现成字段：`market kline --count -1` 取 High / Low 自算极值 | 少数允许自算的场景；注意与 HisHigh 的前复权口径区分，两口径数值差很多。不要用 `-d front`：它是减法复权，高分红股票会出现负价 |
| 5 日均价 | `market more-info` → MA5Value | |
| 历史 K 线、历史走势 | `market kline`（字段见 references/fields/kline.md） | |
| 复权价格、区间收益率、波动率、最大回撤 | `market kline --dividend none`：等比前复权价 = 不复权价 × 同一根的 `ForwardFactor` | 不要用 `front` / `back` 算涨跌幅（减法、加法复权，日涨跌幅失真）；`front_ratio` / `back_ratio` 目前与它们相同。用法与例外见 references/commands/market-kline.md |
| 任意日期区间的最高、最低 | `market kline` 取 High / Low 后自己取极值 | 少数需要自算的场景 |
| 技术指标（MACD、KDJ、RSI、MA…） | `formula indicator` | 不要拿 K 线自己实现指标 |
| 全市场或某个股票池选股 | `sector stocks` 取代码 → `formula scan --kind xg` | 管线写法见 references/conventions/codes-input.md |
| 只知道名称、拼音或代码片段，要证券代码 | `call get_match_stkinfo -p key_word=<关键词>` | 返回 `[{Code, Name}]`，见 references/call/general.md |
| 分红送配、除权除息 | `call get_divid_factors`，`start_time` / `end_time` 可按日期范围取 | references/call/market.md |
| 历史涨跌停数据 | `call get_zdt_data` | references/call/market.md |
| 日线级资金统计（历史主力净额等） | `call get_exday_data` | references/call/market.md |

## 估值与市值

| 用户想要 | 命令与字段 |
|---|---|
| 动态市盈率 / TTM 市盈率 / 静态市盈率 | `market more-info` → DynaPE / StaticPE_TTM / MorePE |
| 市净率 / 股息率 / 贝塔系数 | `market more-info` → PB_MRQ / DYRatio / BetaValue |
| 总市值 / 流通市值（亿） | `market more-info` → Zsz / Ltsz |
| 总股本 / 流通股本 / B股 / H股（万股） | `market stock-info` → J_zgb / ActiveCapital / J_bg / J_hg（字段见 references/fields/stock-info.md） |
| 自由流通股本（万） | `market more-info` → FreeLtgb |
| 每日股本、历史某日的股本 | `call get_gb_info` / `call get_gb_info_by_date`（references/call/market.md） |
| 上市日期 | `market stock-info` → J_start |
| 发行价 | `market more-info` → IPO_Price |
| 所属行业 / 地区 / 行业板块指数代码 | `market stock-info` → rs_hyname / tdx_dyname / blockzscode |

## 涨跌停与连板

| 用户想要 | 命令与字段 |
|---|---|
| 涨停价 / 跌停价 | `market more-info` → ZTPrice / DTPrice |
| 当前是否涨停、跌停 | `market more-info` → FCAmo（大于 0 涨停，小于 0 跌停，官方口径） |
| 换手率 / 量比 / 委比 | `market more-info` → fHSL / fLianB / Wtb |
| 连板天 / 几板 / 连涨天数 / 年涨停天数 | `market more-info` → EverZTCount / LastZTHzNum / ConZAFDateNum / YearZTDay |
| 指数的涨跌家数 | `market snapshot` → UpHome / DownHome（只对指数有效） |
| 板块指数的涨停家数 | `market more-info` → ZTGPNum |
| 最近涨停、跌停的日期 | `market more-info` → ZTDate_Recent / DTDate_Recent |
| 某个股票池里今天涨停的证券 | `sector stocks --market <分类号> --list-type 0` 取代码，管道给 `formula scan C128 --codes-file - --kind xg --args 1`（系统选股公式「N 天内出现以涨停收盘」，自动分批分页）。实测与官方口径 `FCAmo > 0` 基本一致；`get_zdt_data` 本机实测全 0，不可用。解析只数证券键即可，输出线名不固定（实测见过 `OUTPUT1`、`ZTO`），别依赖线名 |
| 全市场的涨停家数、连板家数、封板资金 | `finance query scjy`（字段见 references/finance/scjy.md） |

## 重要日期（都是 more-info 一次取）

| 用户想要 | 字段 |
|---|---|
| 最近解禁日 | RecentReleaseDate |
| 最近回购预案日 / 股权激励预案日 / 定增日 | RecentHGDate / RecentIncentDate / RecentDZDate |
| 最近业绩预告日 / 财报公告日 | NoticeDate_Recent / ReportDate |
| 最近龙虎榜日 / 停牌日 / 北上大额交易日 | TopDate_Recent / StopJYDate_Recent / RecentGGJYDate |

## 公司基本面与资金

| 用户想要 | 命令与字段 |
|---|---|
| 主营构成 / 安全分 / 亮点数 / 形态编号 | `market more-info` → MainBusiness / SafeValue / ShineValue / ShapeValue |
| 扣非净利润 / 研发费用 / 货币资金 / 员工人数 | `market more-info` → KfEarnMoney / RDInputFee / CashZJ / StaffNum |
| 当日主买净额 / 主力净流入（万元） | `market more-info` → Zjl / Zjl_HB |
| 证券名称 / 是否ST / 是否注册制 / 是否可转债 | `market stock-info` → Name / IsSTGP / IsZCZGP；`market more-info` → IsKzz |
| 专业财务报表科目（资产负债、利润、现金流，478 个字段） | `finance query financial --fields FN…`（references/finance/financial.md） |
| 股东人数 / 龙虎榜 / 融资融券明细 / 大宗交易 / 陆股通持股 | `finance query gpjy`（references/finance/gpjy.md） |
| 发行数量 / 业绩预告 / 一致预期目标价 | `finance query gp-one`（references/finance/gp-one.md） |
| 板块市盈率 / 市净率 / 板块总市值 | `finance query bkjy`（references/finance/bkjy.md） |
| 全市场融资余额 / 涨停跌停家数 / 北向资金 / 市场质押率 | `finance query scjy`（references/finance/scjy.md） |

## 股票池、板块与基金

| 用户想要 | 命令 |
|---|---|
| 某分类的全部证券（沪深300、中证2000、科创板、所有 A 股…） | `sector stocks --market <分类号>`（分类号见 references/constants/sector-classification.md） |
| 某板块的成份股 | `sector members <板块代码或名称>` |
| 板块代码列表 | `sector stocks --market 10` |
| 跟踪某指数的全部 ETF | `etf trackzs <指数代码>` |
| 可转债的转股条款、评级、溢价率、转股价值 | `etf kzz <代码>` |
| 交易日列表 | `market trading-dates` |
| 多只证券的基本信息 / 更多信息（单次版要逐只调用） | `call get_stock_info_batch` / `call get_more_info_batch`（references/call/market.md） |

## 账户

| 用户想要 | 命令 |
|---|---|
| 资产、持仓、委托、历史成交 | `trade query <kind> -a <账号>`，只读 |

## 边界：这些数据拿不到

| 需求 | 处置 |
|---|---|
| tick 分笔、逐笔委托明细 | tqcenter 模式不支持分笔数据，只有 L2TicNum / L2OrderNum 两个统计值（more-info） |
| 龙虎榜明细（买卖席位） | 没有直接方法，只有 TopDate_Recent 日期 |
| 下单、撤单 | 超出工具边界，明确告知用户 |
| 表里没有的其他数据 | 按域查 references/call/；目录里也没有，就如实告诉用户取不到 |

## 字段筛选

单只查询全量返回较大。给人看时用 `--fields` 精取，只影响 table/csv：

```bash
tdxcli market more-info 688318.SH --fields HisHigh,HisLow,DynaPE,Zsz
```

程序读数据用 `-f json` 取全量，再自己挑字段。
