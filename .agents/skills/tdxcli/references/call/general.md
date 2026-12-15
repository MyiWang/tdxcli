# 透传目录：通用函数（17 个方法）

用法见 references/commands/call.md。参数名以官方文档的 Python 签名为准（本表「关键参数」列只列必填和常用的）。
「专用命令」列有值的优先用专用命令——它带了分页合并、预热等编排；表里的方法名仅供理解底层。
「副作用」列：只读 / 写客户端 / 交易。写客户端的方法执行前先征得用户确认；交易类不调用。
源文档：`docs/02_通用函数/`。

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| initialize | tqcenter 本地模式的初始化（传 `__file__`，同一文件只能调一次）；经 http 透传无意义，CLI 两个通道都不需要它 | 无 | — | 未测 | 只读 | — |
| refresh_cache | 刷新客户端行情缓存（快照与 K 线）；force=false 时距上次刷新不足 10 分钟不刷 | market、force | `{Error, ErrorId, run_id}`，客户端会弹加载界面 | 未测 | 写客户端 | — |
| refresh_kline | 定向下载/刷新指定证券的历史 K 线缓存；只支持 1d、1m、5m 三种周期 | stock_list*、period* | `{Error, ErrorId, run_id}` | 未测 | 写客户端 | — |
| send_message | 发消息到客户端 TQ 策略界面，消息串里的竖线分隔符或换行都会让客户端分行显示 | msg_str* | 成功字典 | 未测 | 写客户端 | — |
| send_warn | 往客户端发个股预警信号，各列表元素与 stock_list 一一对应 | stock_list*、time_list*、count | `{Error, ErrorId, run_id}` | 未测 | 写客户端 | — |
| send_file | 推送 txt/pdf/html 文件到客户端打开；在 `PYPlugins\file\` 下可只传文件名 | file_path* | 成功字典 | 未测 | 写客户端 | — |
| send_bt_data | 发送个股回测数据，data_list 每个时间点最多 16 个纯数字 | stock_code*、time_list*、data_list、count | `{Error, ErrorId, run_id}` | 未测 | 写客户端 | — |
| download_file | 下载数据文件包到客户端 `PYPlugins\data`：down_type 1 十大股东、2 ETF 申赎、3 舆情、4 股票综合信息、5 经营分析、6 龙虎榜、7 限售解禁 | stock_code*、down_type*、down_time | `{ErrorId, Msg, run_id}` | 未测 | 写客户端 | — |
| subscribe_hq | 订阅个股行情更新，最多 100 条；有更新时回调，回调里要自己再取数据 | stock_list*、callback | `{Error, ErrorId, run_id}` | 未测 | 写客户端 | — |
| get_subscribe_hq_stock_list | 获取当前策略已订阅的股票列表 | 无 | 字符串数组 | ✗ | 只读 | — |
| unsubscribe_hq | 取消订阅个股行情更新 | stock_list* | 成功字典 | 未测 | 写客户端 | — |
| print_to_tdx | 导出多组 DataFrame 到客户端展示面板；df_list 与 jsn_filenames 长度必须一致 | df_list*、jsn_filenames*、sp_name、xml_filename | 无返回值 | 未测 | 写客户端 | — |
| exec_to_tdx | 让客户端执行 treeid 功能串或打开网址（进个股、切页面、装股票池、设预警等） | url* | `{ErrorId, Msg, run_id}` | 未测 | 写客户端 | — |
| set_mainwnd_gp | 把客户端主窗口切到指定证券（只改显示，不影响取数） | stock_code*（须带后缀） | `{ErrorId, Msg, run_id}` | 未测 | 写客户端 | — |
| get_match_stkinfo | 关键词检索证券（支持名称/拼音/代码模糊匹配），选代码利器 | key_word* | `{ErrorId, Value: [{Code, Name}…]}` | ✓ | 只读 | — |
| get_version | 查询 tqcenter 模块的 name、version、date | 无 | `{name, version, date}` | ✗ | 只读 | — |
| get_mainwnd_info | 读客户端主窗口当前显示的证券与视图（Code、Name、ViewStr、Title、窗口矩形等） | 无 | `{ErrorId, Value: {Code, Name, ViewStr, MainFrameRect…}}` | ✓ | 只读 | — |

## 实测记录

- `get_version`：http 网关不支持，报 `MCP不支持该tqcenter方法名`（exit 1）。与 references/conventions/channels.md 记载一致。
- `get_subscribe_hq_stock_list`：同样报 `MCP不支持该tqcenter方法名`。订阅相关能力 http 通道整体不可用。
- `get_match_stkinfo`：`tdxcli -f json call get_match_stkinfo --params-json '{"key_word": "通达信"}'` 返回 `{"ErrorId":"0","Value":[{Code,Name}…]}`，命中板块指数与个股。
- `get_mainwnd_info`：返回 `{"ErrorId":"0","Value":{…}}`，Value 是扁平字段字典（Code、Name、ViewStr、Title、GPType、BlockType、MainFrameRect、ActiveViewRect 等），实测可用。
