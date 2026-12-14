# 常量：交易类（仅 call 透传下单类函数时参考）

CLI 的 trade 域**只读不下单**；下表只在透传 tq.* 交易函数时需要。

| 常量组 | 取值 |
|---|---|
| order_type | STOCK_BUY=0 买 / STOCK_SELL=1 卖；CREDIT_FIN_BUY=69 融资买入 / CREDIT_SLO_SELL=70 融券卖出 |
| price_type | PRICE_MY=0 自填 / PRICE_SJ=1 市价 / PRICE_ZTJ=2 涨停价 / PRICE_DTJ=3 跌停价 |
| account_type | STOCK / CREDIT / FUTURE / OPTION / HKUS |
| 委托状态 | 0 无效 / 1 未成交 / 2 部分成交 / 3 全部成交 / 4 部撤 / 5 全撤 |

注意：实盘下单默认弹窗人工确认；可转债不支持市价单。
