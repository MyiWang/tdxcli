# 透传目录：ETF/可转债/期货（3 个方法）

用法见 references/commands/call.md。参数名以官方文档的 Python 签名为准（本表「关键参数」列只列必填和常用的）。
「专用命令」列有值的优先用专用命令——它带了分页合并、预热等编排；表里的方法名仅供理解底层。
「副作用」列：只读 / 写客户端 / 交易。写客户端的方法执行前先征得用户确认；交易类不调用。
源文档：`docs/07_ETF可转债期货/`。字段见 references/fields/trackzs-etf.md、references/fields/kzz.md。

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| get_trackzs_etf_info | 取跟踪某指数的全部 ETF 及现价、IOPV、规模，选 ETF 用 | zs_code*（指数代码，如 950162.CSI） | `{ErrorId, Value: [{Code, Name, NowPrice, PreClose, IOPV, Zgb, Sz}…]}`，Zgb 净额万份、Sz 规模亿元 | ✓ | 只读 | etf trackzs |
| get_kzz_info | 单只可转债详情：转股价、评级、强赎/回售条款、溢价率、正股价格 | stock_code*、field_list | http 返回 `{ErrorId, Value: [{字段…}]}`——单元素数组，不是 Python 文档画的扁平字典 | ✓ | 只读 | etf kzz |
| get_kzz_info_batch | 批量可转债基础信息，多了 KZZName/HSName/AGNow/KZZNow 等行情字段 | stock_list*、field_list | `{Value: {代码: {字段…}}}`，每批 400 只分页 | ✓ | 只读 | — |

## 使用要点

- 选 ETF 的典型链路：先有指数代码（可用 references/commands/market-kline.md 的代码规则或 get_match_stkinfo 检索），get_trackzs_etf_info 列出全部跟踪它的 ETF，再按 Sz（规模）、IOPV（净值偏差）挑选，最后对选中的 ETF 取 K 线。
- 可转债的典型链路：`sector stocks --market 32` 枚举全市场转债 → get_kzz_info_batch 批量拿转股价、溢价率、强赎价 → 按策略筛选后对个券取 K 线。
- 单只与批量的可转债行情字段名不一致：get_kzz_info 用 AGPrice / KZZPrice，get_kzz_info_batch 用 AGNow / KZZNow，其余字段名相同。跨这两个方法写解析时别复用行情字段键名。
- 期货没有专门方法：直接用 `market kline` / get_market_data 取（期货代码后缀 .CFF/.CZC/.DCE/.SHF 等，见 references/constants/market-suffix.md），持仓量等字段见 get_more_info。

## 实测记录

- 3 个方法全部实测 http 网关支持（`✓`）。
- `get_trackzs_etf_info` 复现命令：`tdxcli -f json call get_trackzs_etf_info --params-json '{"zs_code": "950162.CSI"}'`，实测返回 6 只跟踪 ETF。
- `get_kzz_info` 实测（123090.SZ）：`Value` 是含一个字典的数组而非字典本身，取字段时先取 `Value[0]`。转已到期代码（123039.SZ）时返回 `{"ErrorId":"0","Value":[]}`，空数组、无报错。
- `get_kzz_info_batch` 遇到无数据的转债（实测已到期的 123071.SZ）不报错：`ErrorId` 仍为 0，失败明细放在顶层 `Error: {代码: "get kzz info failed"}`，`Value` 可能为 null。判断成败要同时看 `Error` 和 `Value`。
- `get_kzz_info_batch` 正常时的复现命令：`tdxcli -f json call get_kzz_info_batch --params-json '{"stock_list": ["123090.SZ"], "field_list": []}'`，返回 `Value` 内每只转债一个完整字段字典。
- `get_trackzs_etf_info` 的 `Value` 数组按规模等排序不保证，筛选逻辑自己排；个别 ETF 可能出现 NowPrice 全 0（未上市或停牌品种），按 Sz=0 一并过滤。
- 可转债全列表可先用 `sector stocks --market 32`（get_stock_list('32')）拿到，再喂给批量接口；实测 2026-12-15 全市场 318 只。ETF 同理可用 `--market 31`。
- 本域只有 3 个方法；ETF 申赎清单文件（down_type=2）走 references/call/general.md 的 download_file。
