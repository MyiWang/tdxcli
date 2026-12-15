# 透传目录：交易函数（7 个方法）

用法见 references/commands/call.md。参数名以官方文档的 Python 签名为准（本表「关键参数」列只列必填和常用的）。
「专用命令」列有值的优先用专用命令——它带了分页合并、预热等编排；表里的方法名仅供理解底层。
「副作用」列：只读 / 写客户端 / 交易。写客户端的方法执行前先征得用户确认；交易类不调用。
源文档：`docs/09_交易函数/`。

**交易红线：本 CLI 的 trade 域只做只读查询，绝不调用 order_stock 下单、cancel_order_stock 撤单；stock_account 会碰真实资金账户，也不要透传执行。** 用户明确要查询账户时才用 `trade query`，且须确认客户端已登录对应资金账户。下单、撤单一律提示用户自己去客户端操作。买卖方向、价格类型等枚举见 references/constants/trade-constants.md，返回字段见 references/fields/trade-asset.md、references/fields/trade-orders.md、references/fields/trade-positions.md、references/fields/trade-history.md。

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| stock_account | 取资金账户句柄（>0 有效），是其余查询的前置；tqcenter 模式要求账户已在客户端登录 | account、account_type（STOCK/CREDIT/FUTURE/OPTION/HKUS） | int 句柄；未登录返回 `{Error: 资金账户未登录或不存在, ErrorId: 9}` | 未测 | 交易 | trade query 内部两步编排，勿单独调 |
| query_stock_asset | 查账户资产：余额、可用、总资产、总市值 | account_id* | `{Currency, Balance, Cash, Asset, MarketValue…}`，期货另有权益/保证金字段 | 未测 | 只读 | trade query asset |
| query_stock_orders | 查当日委托；cancelable_only=true 只看可撤 | account_id*、stock_code、cancelable_only | `[{Wtbh, Code, Time, BSFlag, Status, WtPrice, CjPrice, WtVol, CjVol}…]`，Status 含义见 trade-constants | 未测 | 只读 | trade query orders |
| query_stock_positions | 查账户持仓：成本价、总持仓、可用 | account_id* | `[{Code, Cbj, TotalVol, CanUseVol}…]`，期货另有多空方向字段 | 未测 | 只读 | trade query positions |
| query_history_trade | 查某只证券的历史成交记录（须先登录交易账户）；stock_code 不能为空 | account_id*、stock_code* | `[{Date, Time, Code, Name, BSFlag, CjPrice, CjVol}…]`，无记录时空列表 | 未测 | 只读 | trade query history |
| order_stock | 下单买卖。实盘默认弹窗待人工确认；可转债不支持市价单 | account_id*、stock_code*、order_type*、order_volume*、price_type*、price* | `{Value: 0失败/1待确认/2成功, Wtbh, Msg}` | 未测 | 交易 | — |
| cancel_order_stock | 按委托编号撤单，用 query_stock_orders 拿 Wtbh | account_id*、stock_code*、order_id* | `{Value: 0/1, Msg}` | 未测 | 交易 | — |

## 实测记录

- **全部未实测**：查询类的前置 stock_account 属于禁跑清单（会碰真实资金账户），拿不到句柄就无法验证查询方法；order_stock、cancel_order_stock 是交易操作，永不执行。
- 查询类 4 个方法（query_stock_asset / orders / positions / history）的专用命令 `trade query <kind>` 已在 CLI 中实现两步编排（先 stock_account 取句柄再查询），未登录时 `trade query` 会报「资金账户句柄无效」或「stock_account 失败: 资金账户未登录或不存在」，这是排错入口。
- 以上返回形状均整理自 `docs/09_交易函数/` 官方文档与 tdxcli 源码（tdxcli/service/trade_service.py），使用时以实跑报错为准。

## 边界备忘（整理自官方文档，未经实跑验证）

- stock_account 只在客户端登录了对应账户时返回有效句柄；account 留空默认当前登录账户。account_type 五类：STOCK（股票，含港股通）、CREDIT（信用）、FUTURE（期货通期货账号必选）、OPTION（期权）、HKUS（港美股）。
- 委托查询只能查当日；撤单后 Status 变为 0 无效、4 部撤或 5 全撤（见 references/constants/trade-constants.md）。
- 官方支持的下单环境：通达信模拟系统（mockweb.tdx.com.cn）账号，或券商开通 TQ 支持的实盘版本；实盘下单默认弹窗人工确认，order_stock 返回 `Value: 1` 表示待用户确认、2 才是成功。
- query_history_trade 的 stock_code 必填且一次只能查一只；返回空列表表示无成交记录。
- 这些方法在 tqserver/tdxaidata（云端）模式下另有积分与 TdxAiData.ini 配置要求，与本地 CLI 场景无关，此处不展开。
