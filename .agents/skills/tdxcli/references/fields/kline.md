# 字段字典：历史 K 线 get_market_data（market kline）

`market kline` 每只证券每个周期一根 K 线，各字段是等长的数组。http 通道全是字符串，tqcenter 通道是数字。

| 字段 | 说明 |
|---|---|
| Date | 日期，`YYYYMMDD` |
| Time | 时间，`HHMMSS`；日线及以上周期恒为 `0` |
| Open | 开盘价（元） |
| High | 最高价（元） |
| Low | 最低价（元） |
| Close | 收盘价（元） |
| Volume | 成交量，量的最小单位（股票是股，除以 100 才是手；期货期权是张） |
| Amount | 成交额（万元） |
| ForwardFactor | 前复权因子，仅 `--dividend none` 且取全量时是有效值；其他情况为 0 |
| VolInStock | 持仓量，仅期货期权有效，其他品种恒为 0 |

- A 股和 ETF 的成交量和成交额不含盘后固定价格交易的成交。
- 沪深京指数的分钟线：`Volume` 是成交额的 1/100，不是实际成交量。
- 单次请求最多返回 240000 条（证券数 × 周期数），超限需要分批取。
- 不传 `--fields` 时 http 通道按字母序返回字段；每只证券的数据块里还混有一个标量 `ErrorId`，读数据时跳过。
