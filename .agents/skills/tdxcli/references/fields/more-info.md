# 字段字典：证券更多信息 get_more_info（market more-info）（共 96 个字段）

`market more-info <代码>` 的返回字段，全部是字符串。日期是 `YYYYMMDD`，`0` 表示没有。说明里带了「(万元)」「(亿)」等后缀的单位以说明为准；价格为元。要少量字段用 `--fields`，只影响 table/csv。

## 基本画像

| 字段 | 说明 |
|---|---|
| MainBusiness | 主营构成 |
| SafeValue | 安全分 |
| ShineValue | 亮点数 |
| ShapeValue | 短期形态+中期形态+长期形态 编号 |

## 交易状态

| 字段 | 说明 |
|---|---|
| TPFlag | 停牌标识 |
| ZTPrice | 涨停价 |
| DTPrice | 跌停价 |
| HqDate | 行情日期 |

## 分钟涨速

| 字段 | 说明 |
|---|---|
| Zangsu1 | 1分钟涨速 |
| Zangsu2 | 2分钟涨速 |
| Zangsu3 | 3分钟涨速 |
| Zangsu4 | 4分钟涨速 |

这四个字段官方文档有列出，但 http 通道实测不返回（返回前先确认键存在）。

## 换手、量比、市值

| 字段 | 说明 |
|---|---|
| fHSL | 换手率 |
| fLianB | 量比 |
| Wtb | 委比 |
| Zsz | 总市值(亿) |
| Ltsz | 流通市值(亿) |

## 分钟量价

| 字段 | 说明 |
|---|---|
| vzangsu | 量涨速 |
| Fzhsl | 分钟换手率 |
| FzAmo | 2分钟金额(万元) |
| VOpenZAF | 抢筹涨幅 |

## 多周期涨幅

| 字段 | 说明 |
|---|---|
| ZAF | 涨幅 |
| OpenZAF | 开盘涨幅（官方文档未列出，http 通道实测返回；数值等于 (开盘价 − 昨收) / 昨收） |
| ZAFYesterday | 昨日涨幅 |
| ZAFPre2D | 前天涨幅 |
| ZAFPre5 | 5日涨幅 |
| ZAFPre10 | 10日涨幅 |
| ZAFPre20 | 20日涨幅 |
| ZAFPre30 | 30日涨幅 |
| ZAFPre60 | 60日涨幅 |
| ZAFYear | 年初至今涨幅 |
| ZAFPreMyMonth | 涨幅(本月来) |
| ZAFPreOneYear | 涨幅(一年来) |

## 主力资金

| 字段 | 说明 |
|---|---|
| Zjl | 主买净额(万元) |
| Zjl_HB | 主力净流入(万元) |

## 买卖与 L2 统计

| 字段 | 说明 |
|---|---|
| TotalBVol | 总买量 |
| TotalSVol | 总卖量 |
| BCancel | 总撤买量 |
| SCancel | 总撤卖量 |
| L2TicNum | L2逐笔成交数 |
| L2OrderNum | L2逐笔委托数 |

## 封单与开盘

| 字段 | 说明 |
|---|---|
| FCAmo | 封单额(万元) |
| FCb | 封成比 |
| OpenAmo | 开盘金额(万元)(A股和板块指数有效) |
| OpenZTBuy | 竞价涨停买入金额(万元) |

## 昨日与近 3 日统计

| 字段 | 说明 |
|---|---|
| OpenAmoPre1 | 昨开盘金额(万元) |
| OpenVolPre1 | 昨开盘量 |
| CJJEPre1 | 昨成交额(万元) |
| CJJEPre3 | 3日成交额(万元) |
| FDEPre1 | 昨封单额(万元) |
| FDEPre2 | 前封单额(万元) |

## 涨停与连板

| 字段 | 说明 |
|---|---|
| ZTGPNum | 板块指数的涨停家数 |
| LastStartZT | 几天 |
| LastZTHzNum | 几板 |
| EverZTCount | 连板天 |
| ConZAFDateNum | 连涨天数 |
| YearZTDay | 年涨停天数 |

## 价格统计

| 字段 | 说明 |
|---|---|
| MA5Value | 5日均价 |
| HisHigh | 52周最高（**前复权口径**：实测与「全量前复权 K 线的 52 周极值」精确一致；拿不复权 K 线核对会对不上） |
| HisLow | 52周最低（前复权口径，同上） |
| IPO_Price | 发行价 |

## 估值

| 字段 | 说明 |
|---|---|
| More_YJL | ETF,LOF溢价率 |
| BetaValue | 贝塔系数 |
| DynaPE | 动态市盈率 |
| MorePE | 市盈率(港股:动,其他扩展:静) |
| StaticPE_TTM | 市盈率(TTM) |
| DYRatio | 股息率 |
| PB_MRQ | 市净率(MRQ) |

## 品种标识与期货期权

| 字段 | 说明 |
|---|---|
| IsT0Fund | 是否是T+0基金 |
| IsZCZGP | 是否是注册制A股 |
| IsKzz | 是否是可转债 |
| Kzz_HSCode | 可转债对应的正股代码 |
| QHMainYYMM | 主力合约关联的月份(期货),主力和次主力 |
| PreVolIn | 昨持仓量(期货期权有效) |
| VolInStock | 持仓量(期货期权有效) |
| ClearPrice | 结算价(期货期权有效) |
| PreMinum | 基差/溢价 |

## 股本与财务摘要

| 字段 | 说明 |
|---|---|
| FreeLtgb | 自由流通股本(万) |
| Yield | 应计利息(债券),占款天数(回购) |
| KfEarnMoney | 扣非净利润(万元) |
| RDInputFee | 研发费用(万元) |
| CashZJ | 货币资金(万元) |
| PreReceiveZJ | 合同负债(万元) |
| OtherQYJzc | 其它权益工具(万元) |
| StaffNum | 员工人数 |

## 重要日期

| 字段 | 说明 |
|---|---|
| RecentGGJYDate | 最近北上大额交易日 |
| RecentHGDate | 最近回购预案日 |
| RecentIncentDate | 最近股权激励预案日 |
| NoticeDate_Recent | 最近业绩预告日 |
| RecentReleaseDate | 最近解禁日 |
| RecentDZDate | 最近定增日 |
| ReportDate | 最近财报公告日期 |
| ZTDate_Recent | 近2年最近涨停板日期 |
| DTDate_Recent | 近2年最近跌停板日期 |
| TopDate_Recent | 近2年最近龙虎榜日期 |
| StopJYDate_Recent | 最近停牌日期 |

## 使用提示（来自官方文档）

- 委比 = (五个买盘之和 − 五个卖盘之和) / (五个买盘之和 + 五个卖盘之和) × 100；买盘或卖盘为空（如涨停、跌停）时为 0。
- 判断涨停跌停用 `FCAmo`：大于 0 是涨停，小于 0 是跌停。
- 日期类字段为 `0` 表示近期没有该事件。
