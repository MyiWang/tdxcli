# 透传目录：调用通达信公式（15 个方法）

用法见 references/commands/call.md。参数名以官方文档的 Python 签名为准（本表「关键参数」列只列必填和常用的）。
「专用命令」列有值的优先用专用命令——它带了分页合并、预热等编排；表里的方法名仅供理解底层。
「副作用」列：只读 / 写客户端 / 交易。写客户端的方法执行前先征得用户确认；交易类不调用。
源文档：`docs/08_调用通达信公式/`。周期与复权 int 取值见 references/constants/kline-params.md。

## 已有专用命令（9 个）

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| formula_zb | 单只证券算技术指标公式 | formula_name*、formula_arg、xsflag | `{ErrorId, Value: {输出线: [值…]}}`；依赖公式引擎上下文，见实测记录 | ✓ | 只读 | formula indicator |
| formula_xg | 单只证券跑条件选股公式 | formula_name*、formula_arg | `{ErrorId, Value: {输出线: [0/1…]}}`，1 表示命中 | ✓ | 只读 | formula indicator |
| formula_exp | 单只证券跑专家系统公式（ENTERLONG/EXITLONG 信号） | formula_name*、formula_arg | 同上，信号线取值 0/1 | ✓ | 只读 | formula indicator |
| formula_process_mul_xg | 批量条件选股：只返回命中的证券；支持 back_test 日线组合回测 | formula_name*、stock_list*、formula_arg、count、return_count、return_date、dividend_type、bt_config | `{代码: {输出线: [{Date, Value}…]}}`，另含 backtest_task_id 与 bt_result（回测 19 字段，全字符串） | ✓ | 只读 | formula scan --kind xg |
| formula_process_mul_zb | 批量算指标公式，全池返回（不支持回测） | formula_name*、stock_list*、formula_arg、xsflag、count、return_count、return_date、dividend_type | `{代码: {输出线: [{Date, Value}…]}}` | ✓ | 只读 | formula scan --kind zb |
| formula_process_mul_exp | 批量专家公式，支持回测 | 同 mul_zb，另加 back_test、bt_config | 同 mul_xg | 未测 | 只读 | formula scan --kind exp |
| formula_by_src | 临时公式源码批量计算，公式只在本次调用生效 | formula_src*、stock_list*、stock_period、count、return_count、return_date、xsflag、dividend_type、formula_type | `{代码: {输出线: [{Date, Value}…]}}`；formula_type=1 时只回命中者 | ✓ | 只读 | formula run-src |
| formula_get_all | 系统缺省公式列表；formula_type 0 指标 / 1 条件选股 / 2 专家系统 | formula_type | `{ErrorId, Value: [{acCode, acName, isSys}…]}` | ✓ | 只读 | formula list |
| formula_get_info | 指定公式的参数与输出线定义，决定 formula_arg 该传几个参数 | formula_type、formula_code* | `{ErrorId, Value: {acCode, ParaNum, Para: [{ParaName, Min, Max, Default}], LineNum, Line: [{LineName}]}}` | ✓ | 只读 | formula info |

## 只能透传（6 个）

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| formula_set_data_info | 给公式引擎喂 K 线区间（股票、周期、count、复权），zb/xg/exp 单票计算的前置步骤；后设覆盖先设 | stock_code*、stock_period、count、dividend_type | 成功字典 | 未测 | 写客户端 | formula indicator 内部已编排，勿单独调 |
| formula_set_data | 同上，但喂的是自备 K 线数据（须经 formula_format_data 格式化） | stock_code*、stock_period*、stock_data*、count*、dividend_type | 成功字典 | 未测 | 写客户端 | — |
| formula_format_data | 把 get_market_data 的返回整理成 formula_set_data 要的格式；纯本地函数 | data_dict* | `{代码: [{Date, Amount, Volume, Close, Open, High, Low}…]}` | ✗ | 只读 | — |
| formula_get_data | 读公式引擎当前设置的 K 线数据（须先 set 过才有意义） | 无 | `{Code, ErrorId, Value: [每根 K 线一个字典]}` | ✓ | 只读 | — |
| formula_by_file | 从本地 txt 文件读公式源码批量计算，返回结构同 formula_by_src | formula_file*（客户端本地路径）、stock_list*、count、return_count、formula_type | 同 formula_by_src | ✓ | 只读 | — |
| formula_set | 把公式源码写入客户端公式管理器（可删除同名公式）；改动客户端公式库 | formula_src、formula_name*、formula_type、draw_type、del_flag、at_once | 成功字典 | 未测 | 写客户端 | — |

## 实测记录

- 已实测 `✓` 的：formula_zb、formula_xg、formula_exp、formula_process_mul_xg、formula_process_mul_zb、formula_by_src、formula_get_all、formula_get_info、formula_get_data、formula_by_file。`formula_process_mul_exp` 与 mul_zb 同族未单独跑，标未测。
- **单票 formula_zb/xg/exp 依赖网关公式引擎的当前上下文**：不经 formula_set_data_info 预热直接 `call`，引擎会用上次遗留的取数区间算（实测 formula_zb 返回了约 40 根、formula_get_data 读出的数据日期停在旧交易日），结果不可控。CLI 里不要裸调这三个方法，一律走 `formula indicator`（预热编排见该命令文档）。
- **选股类无一命中时 `Value` 键整个缺失**：`call formula_process_mul_xg --params-json '{"formula_name": "UPN", "formula_arg": "3", "stock_list": ["688318.SH", "600000.SH"], "count": 10, "return_count": 1}'` 返回里只有 `StockBatchPaged` 分页元数据，没有 `Value`。判断「无命中」别用 Value 为空，先看有没有这个键。formula_by_src 的 formula_type=1 同现象。
- `formula_by_src` 复现命令（命中形状）：`tdxcli -f json call formula_by_src --params-json '{"formula_src": "UP3:UPNDAY(CLOSE,3);", "stock_list": ["688318.SH"], "stock_period": "1d", "count": 10, "return_count": 1, "return_date": true, "formula_type": 0}'` 返回 `{"688318.SH": {"UP3": [{"Date": "20261215", "Value": "0.000"}]}, "ErrorId": "0", …}`。
- `formula_by_file` 网关支持该方法名；文件不存在时返回业务错误 `ErrorId=10, Error=公式文件打开失败`（复现：传一个不存在的路径）。文件须在客户端所在机器上。
- `formula_format_data` 报 `MCP不支持该tqcenter方法名`（exit 1）：它是本地纯函数，网关未开放。tqcenter 通道才可用。
- formula_get_all（type 0）实测返回 242 个系统指标公式。
- count（预热条数）不足时结果不可信：文档与实跑一致显示递归指标在 K 线太少时输出异常值，`formula indicator` 的 warmup 编排已处理。
