# 字段字典：账户委托 query_stock_orders（trade query orders）（共 12 个字段）

`trade query orders` 的返回字段，每笔委托一条记录。`Status`：0 无效 / 1 未成交 / 2 部分成交 / 3 全部成交 / 4 部撤 / 5 全撤。

| 字段 | 说明 |
|---|---|
| Wtbh | 委托编号 |
| Code | 股票代码 |
| Time | 时间，HHMMSS |
| BSFlag | 买卖标志,0买 1卖 -1撤单 |
| KPFlag | 开平标志，0开仓1平仓2平今 |
| WTFS | 市价方式，根据沪深市场不一样 |
| Status | 委托状态 |
| WtDate | 撤单标志，为1表示已撤,为2表示是夜盘单 |
| CjPrice | 成交价 |
| CjVol | 成交数量 如果是撤,则为负值 |
| WtPrice | 委托价 |
| WtVol | 委托数量 如果是撤,则为负值 |
