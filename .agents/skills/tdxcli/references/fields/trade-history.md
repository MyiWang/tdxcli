# 字段字典：历史成交 query_history_trade（trade query history）（共 7 个字段）

`trade query history` 的返回字段，每笔成交一条记录。`BSFlag`：0 买 / 1 卖 / -1 撤单。

| 字段 | 说明 |
|---|---|
| Date | 成交日期，格式 YYYYMMDD |
| Time | 成交时间，格式 HHMMSS |
| Code | 证券代码，带市场后缀 |
| Name | 证券名称 |
| BSFlag | 买卖标志，0 为买入 |
| CjPrice | 成交价格 |
| CjVol | 成交量 |
