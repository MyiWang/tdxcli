# 字段字典：实时快照 get_market_snapshot_batch（market snapshot）（共 26 个字段）

`market snapshot` 每只证券的字段。沪深京品种的 `Volume`、`NowVol` 单位是手；五档 `Buyp`、`Buyv`、`Sellp`、`Sellv` 各是 5 个元素的列表——指数（含板块指数）例外，这四个字段退化成标量（`"0.00"` / `"0"`）。`UpHome` / `DownHome` 只对指数有值：上证指数统计沪市品种、板块指数统计成份股，个股恒为 0。

官方文档列 26 个字段，其中 `RefreshTime` 实测两个通道都不返回，实际 25 个。

| 字段 | 说明 |
|---|---|
| ItemNum | 快照笔数 |
| LastClose | 前收盘价 |
| Open | 开盘价 |
| Max | 最高价 |
| Min | 最低价 |
| Now | 现价 |
| Volume | 总手 |
| NowVol | 现手（总手差） |
| RefreshTime | 行情刷新时间，格式 HHMMSS（官方文档列为默认返回，实测不返回） |
| Amount | 总成交金额 |
| Inside | 内盘（板块指数时为跌停家数） |
| Outside | 外盘（板块指数时为涨停家数） |
| TickDiff | 笔涨跌（价位差） |
| InOutFlag | 内外盘标志：0=Buy, 1=Sell, 2=Unknown |
| Jjjz | 基金净值 |
| Buyp | 五档买价（5 个数据） |
| Buyv | 五档买盘量（5 个数据） |
| Sellp | 五档卖价（5 个数据） |
| Sellv | 五档卖盘量（5 个数据） |
| UpHome | 上涨家数（对指数有效） |
| DownHome | 下跌家数（对指数有效） |
| Before5MinNow | 5 分钟前价格 |
| Average | 均价 |
| XsFlag | 小数位数 |
| Zangsu | 涨速 |
| ZAFPre3 | 3 日涨幅 |
