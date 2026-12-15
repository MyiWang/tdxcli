# 透传目录：财务（9 个方法）

用法见 references/commands/call.md。参数名以官方文档的 Python 签名为准（本表「关键参数」列只列必填和常用的）。
「专用命令」列有值的优先用专用命令——它带了分页合并、预热等编排；表里的方法名仅供理解底层。
「副作用」列：只读 / 写客户端 / 交易。写客户端的方法执行前先征得用户确认；交易类不调用。
源文档：`docs/04_财务类数据/`。字段字典见 references/finance/（financial、gp-one、gpjy、bkjy、scjy）。

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| get_financial_data | 专业财务数据（FN 字段 350+ 指标，含三大报表、比率、单季度、业绩预告）；需客户端先下载专业财务数据包 | stock_list*、field_list*、start_time*、end_time、report_type（announce_time 按公告日 / tag_time 按报告期） | `{Value: {代码: {FN…: [列数组], announce_time: […], tag_time: […]}}}`，列式与行对齐 | ✓ | 只读 | finance query financial |
| get_financial_data_by_date | 取指定报告期的专业财务数据；year/mmdd 都为 0 是最新财报，year=0 且 mmdd 小于 300 表示向前推 mmdd 期 | stock_list*、field_list*、year*、mmdd* | `{Value: {代码: {FN…: 标量}}}` | ✓ | 只读 | — |
| get_gp_one_data | 个股单项数据（GO 字段 48 个：发行价、一致预期族、解禁、业绩预告/快报族等） | stock_list*、field_list* | `{Value: {代码: {GO…: 标量}}}` | ✓ | 只读 | finance query gp-one |
| get_gpjy_value | 股票交易数据（GP 字段 52 个：股东户数、龙虎榜、融资融券、涨跌停族、质押等），按时间段返回序列；需客户端先下载股票数据包 | stock_list*、field_list*、start_time、end_time | `{Value: {代码: {GP…: [{Date, Value: [两元数组]}…]}}}`，一个指标内含两个子项 | ✓ | 只读 | finance query gpjy |
| get_gpjy_value_by_date | 取指定期的股票交易数据；year=0 且 mmdd=0 最新，mmdd=1、2…倒数第 2、3…个 | stock_list*、field_list*、year*、mmdd* | `{Value: {代码: {GP…: [两元数组]}}}` | ✓ | 只读 | — |
| get_bkjy_value | 板块交易数据（BK 字段 15 个：板块估值、涨跌家数、涨停高度、两融、陆股通等）；stock_list 传板块代码如 880660.SH | stock_list*、field_list*、start_time、end_time | `{Value: {代码: {BK…: [{Date, Value: [两元数组]}…]}}}` | ✓ | 只读 | finance query bkjy |
| get_bkjy_value_by_date | 取指定期的板块交易数据 | stock_list*、field_list*、year*、mmdd* | `{Value: {代码: {BK…: [两元数组]}}}` | ✓ | 只读 | — |
| get_scjy_value | 市场交易数据（SC 字段 42 个：全市场两融、涨跌停家数、ETF 份额、龙虎榜、质押率等），全市场一份、无代码层 | field_list*、start_time、end_time | `{Value: {SC…: [{Date, Value: [两元数组]}…]}}` | ✓ | 只读 | finance query scjy |
| get_scjy_value_by_date | 取指定期的市场交易数据 | field_list*、year*、mmdd* | `{Value: {SC…: [两元数组]}}` | ✓ | 只读 | — |

## 使用要点

- 五族字段的取数语义分两类：时间段版（start_time/end_time）返回区间序列，指定日期版（year/mmdd）返回单期快照。year/mmdd 都为 0 是最新一期；mmdd 为 1、2、3… 是倒数第 2、3、4… 期；get_financial_data_by_date 另有语义：year=0 且 mmdd 小于 300 表示向前推 mmdd 期，mmdd 是 331/630/930/1231 时取对应季报。
- 每个字段的子项数不同：BK9 是「上涨家数 下跌家数」两元，BK12 是「涨停家数 曾涨停家数」两元，FN 族多数是单元值。两元字段的 `Value` 数组按下标取，含义只能查 references/finance/ 下对应字段字典。
- 数据前提：get_financial_data 族需客户端下载**专业财务数据**包；get_gpjy_value / get_bkjy_value / get_scjy_value 族需下载**股票数据包**（板块/市场数据）。没下载时返回空，不是报错。
- get_bkjy_value 的 stock_list 传板块代码（880xxx，可用 `sector stocks --market 10` 枚举），不是个股。

## 实测记录

- 以上 9 个方法全部实测 http 网关支持（`✓`）。除 get_scjy_value / get_scjy_value_by_date（无股票层）外都带 `StockBatchPaged` 分页元数据；`call` 只取第一页，超 400 只要自己带 `stock_batch_start_index` 续页。
- http 通道的时间段版本（get_financial_data / get_gpjy_value / get_bkjy_value / get_scjy_value）返回列式结构：每个字段一个数组，`announce_time`、`tag_time` 也是数组、与字段按下标对齐；与 Python 版「每股一个 DataFrame（行是报告期）」形状不同。
- `field_list` 大小写不敏感实测成立：请求 `Fn193` 与 `FN193` 都返回键名 `FN193`。
- 传了某个板块/个股没有的字段时不报错，返回里直接没有该键；如 get_gpjy_value 请求 GP1、GP3，返回里只有命中的字段。
- 复现命令：`tdxcli -f json call get_financial_data_by_date --params-json '{"stock_list": ["688318.SH"], "field_list": ["FN193", "FN194"], "year": 0, "mmdd": 0}'` 返回 `{"ErrorId":"0","Value":{"688318.SH":{"FN193":"251.78","FN194":"72.01"}}, …}`。
