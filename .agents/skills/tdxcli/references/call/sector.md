# 透传目录：分类板块与自选股（12 个方法）

用法见 references/commands/call.md。参数名以官方文档的 Python 签名为准（本表「关键参数」列只列必填和常用的）。
「专用命令」列有值的优先用专用命令——它带了分页合并、预热等编排；表里的方法名仅供理解底层。
「副作用」列：只读 / 写客户端 / 交易。写客户端的方法执行前先征得用户确认；交易类不调用。
源文档：`docs/05_分类板块成份股/`、`docs/06_自选股自定义板块/`。分类号与板块 domain 见 references/constants/sector-classification.md。

## 系统分类与板块（只读，4 个）

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| get_stock_list | 按分类号取证券列表：5 全部A股、11~18 行业/概念/风格/地区板块、23~28 宽基成份、31 ETF、32 可转债等，完整表见 references/constants/sector-classification.md | market*、list_type（0 仅代码 / 1 代码+名称） | `{ErrorId, Value: [代码…]}` 或 list_type=1 时 `[{Code, Name}…]` | ✓ | 只读 | sector stocks |
| get_sector_list | A 股全部板块代码列表（相当于 get_stock_list('10')） | list_type | 文档说返回 880xxx 板块代码；http 网关实测返回的是自选股个股列表（见实测记录） | ✓ | 只读 | sector list |
| get_sector_list_ds | 扩展市场板块代码列表（相当于 get_stock_list('110')），如港股板块 HK0201.UZ | list_type | 文档样本是 `{Code, Name}` 列表；http 实测返回空数组 | ✓ | 只读 | sector list --ds |
| get_stock_list_in_sector | 板块成份股：可传板块指数代码或名称（880081.SH、钛金属），block_type=1 传自定义板块简称（ZXG 自选股、TJG 条件股）；不支持全部A股类板块 | block_code*、block_type、list_type | `{ErrorId, Value: [代码…]}` 或 list_type=1 时 `[{Code, Name}…]` | ✓ | 只读 | sector members |

## 自选股/自定义板块（8 个，其中 6 个写客户端）

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| get_user_sector | 自定义板块列表 | block_bond（0 股票 / 1 债券 / 2 主体，可省略） | `{ErrorId, Value: [{Code, Name}…]}`，Code 是板块简称 | ✓ | 只读 | — |
| get_stock_mark | 个股标记：标记标志位与标记文字 | stock_list* | `{Value: {代码: {mark_flag, mark_text}}}`，未设置时为 0 和空串 | ✓ | 只读 | — |
| create_sector | 创建自定义板块；block_code 一般取名称汉字拼音首字母 | block_code*、block_name*、block_bond | `{Error, ErrorId, run_id}` | 未测 | 写客户端 | — |
| delete_sector | 删除自定义板块 | block_code*、block_bond | 成功字典 | 未测 | 写客户端 | — |
| rename_sector | 重命名自定义板块 | block_code*、block_name*、block_bond | 成功字典 | 未测 | 写客户端 | — |
| clear_sector | 清空自定义板块的成份股（板块本身保留） | block_code*、block_bond | 成功字典 | 未测 | 写客户端 | — |
| send_user_block | 向自定义板块添加成份股；block_code 传空加到临时条件股，传空列表则清空该板块；ZXG 是自选股 | block_code*、stock_list*、show、block_bond | `{Error, ErrorId, run_id}` | 未测 | 写客户端 | — |
| del_user_block | 从自定义板块移除成份股，只删证券不删板块；stock_list 为空直接返回空字典 | block_code*、stock_list*、show、block_bond | `{ErrorId, Msg, run_id}` | 未测 | 写客户端 | — |

## 实测记录

- 6 个只读方法全部实测 http 网关支持（`✓`）。
- **`get_sector_list` 网关怪癖**：`tdxcli -f json call get_sector_list --params-json '{"list_type": 0}'` 返回的是一串个股代码（600233.SH、000100.SZ…，即当前自选股），不是文档样本里的 880xxx 板块代码。要板块代码改用 `sector stocks --market 10`（同一份数据的另一条路），或 `-C tqcenter sector list`。references/conventions/channels.md 已记载同一现象。
- `get_sector_list_ds` 网关接受该方法（ErrorId 0），但本机客户端返回空数组——扩展行情板块数据未下载时如此，别把它当成无扩展板块。
- `get_stock_list_in_sector` 用 880081.SH 实测返回 3 只 ETF 成份，与文档样本一致；文档提醒：传不支持的代码（如 880001.SH）会默认返回自选股列表。
- 6 个写方法未实测：会改动客户端板块配置，按红线禁跑。
