# finance query —— 财务与交易数据（按 kind 分发到五个 tq 方法）

封装 `get_financial_data` / `get_gp_one_data` / `get_gpjy_value` / `get_bkjy_value` / `get_scjy_value`，
`kind` 位置参数决定调哪一个；代码超过一批（400 只）自动分页合并。五个 kind 在默认 http 通道都可用
（网关参数名 `table_list` 已由 CLI 自动适配）。最该知道的一件事：**所有 kind 都必须显式传 `--fields`**，
不传时 scjy 报错（exit 2），其余四个静默返回空（该代码是 `null` 或只剩时间键）。

## 五个 kind 的差异

| kind | 封装方法 | 要代码 | 代码是什么 | `--fields` | `--start`/`--end` | `--report-type` | 字段字典 | 返回形状（http） |
|---|---|---|---|---|---|---|---|---|
| `financial` | get_financial_data | 是 | 证券代码 | 必传，不传无 FN 字段 | 生效 | 生效 | references/finance/financial.md | `{代码: {字段: [按报告期排列的值…]}}` |
| `gp-one` | get_gp_one_data | 是 | 证券代码 | 必传，不传为 `null` | 忽略 | 忽略 | references/finance/gp-one.md | `{代码: {字段: 标量}}` |
| `gpjy` | get_gpjy_value | 是 | 证券代码 | 必传，不传为 `null` | 生效 | 忽略 | references/finance/gpjy.md | `{代码: {字段: [{Date, Value: [值1, 值2]}, …]}}` |
| `bkjy` | get_bkjy_value | 是 | 板块指数代码（`881355.SH`） | 必传，不传为 `null` | 生效 | 忽略 | references/finance/bkjy.md | 同 gpjy |
| `scjy` | get_scjy_value | 否，传了也被忽略 | — | 必填，CLI 强制 | 生效 | 忽略 | references/finance/scjy.md | `{字段: [{Date, Value: [值1, 值2]}, …]}`，没有代码层 |

## 语法

`tdxcli [全局选项] finance query <kind> [codes...] [--codes-file 文件] [--fields 码,…] [--start YYYYMMDD] [--end YYYYMMDD] [--report-type 口径]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `kind` | 是 | — | `financial` / `gp-one` / `gpjy` / `bkjy` / `scjy`；其他值 exit 2 |
| `codes` | financial、gp-one、gpjy、bkjy 必选 | 无 | 证券或板块代码，可多只；scjy 不需要（传了也被忽略） |
| `--codes-file` | 与 `codes` 二选一 | 无 | 从文件或 stdin（`-`）读代码列表，见 references/conventions/codes-input.md |
| `--fields` | 是 | 空 | 字段码逗号分隔（如 `FN1,FN4`、`SC1,SC2`）；只有 scjy 缺它时报错 |
| `--start` | 否 | 空 | 起始日期 `YYYYMMDD`；空 = 不限（取全部本地历史） |
| `--end` | 否 | 空 | 结束日期 `YYYYMMDD` |
| `--report-type` | 否 | `report_time` | 仅 financial：`announce_time` 按公告日期筛、`tag_time` 按报告期筛；无效值不报错，按默认口径返回 |

## 输入

- 代码格式与多只写法见 references/conventions/codes-input.md；bkjy 传板块指数代码（`880660.SH`、`881355.SH`），传个股代码静默返回 `null`。
- `--start`/`--end` 不是 `YYYYMMDD` 就 exit 2；不传则取客户端已有的全部历史（gpjy 实测单只可返回 1600 多期）。
- 字段码 → 中文说明按 kind 查 `references/finance/<kind>.md`；字段在请求窗口内没有数据时，它不会以空序列出现，而是**整个键消失**，解析时按键存在与否判断。
- `--report-type` 决定 `--start/--end` 卡在哪个日期上：`announce_time` 卡公告日，`tag_time` 卡报告期。

## 输出

时间序列类（gpjy / bkjy / scjy）：字典头说的「双值序列」体现在每个元素的 `Value` 是两个值——
字段说明里的两个子指标各占一位，只有一个子指标的字段第二位补 `0.00`。不同字段的序列互不对齐，
每个元素自带 `Date`，不要按下标跨字段对齐。

json（http，gpjy 实测）：

```json
{
  "ErrorId": "0",
  "StockBatchPaged": true,
  "Value": {
    "688318.SH": {
      "GP03": [
        {"Date": "20251201", "Value": ["138873.38", "54770.00"]},
        {"Date": "20251202", "Value": ["138194.45", "55369.00"]},
        "…"
      ]
    }
  },
  "stock_total": 1
}
```

scjy 同上但 `Value` 直接是 `{字段: […]}`，没有代码层。

gp-one 是当下快照，无日期层：

```json
{
  "ErrorId": "0",
  "Value": {
    "688318.SH": {"GO1": "107.41", "GO2": "1667.00"}
  }
}
```

financial 每个字段是按报告期升序的值数组，末尾附 `announce_time` / `tag_time` 两个等长数组，
**报告期靠下标对齐这两个数组确定**，不传 `--start/--end` 也能对上：

```json
{
  "ErrorId": "0",
  "StockBatchPaged": true,
  "Value": {
    "600519.SH": {
      "FN1": ["21.38", "36.18", "51.53"],
      "announce_time": ["20250430", "20250813", "20251030"],
      "tag_time": ["20250331", "20250630", "20250930"]
    }
  },
  "has_more_stock_batch": false,
  "next_stock_batch_index": 1,
  "stock_batch_count": 1,
  "stock_batch_end_index": 1,
  "stock_batch_start_index": 0,
  "stock_total": 1
}
```

单只查询也会带 `StockBatchPaged` / `stock_total` 等分页元数据键（代码 >400 只时 `has_more_stock_batch` 为 true，
CLI 已自动翻页合并；发生合并时另有 `merged_pages` 键）。解析时跳过这些键即可。

- 值全是字符串，参与计算前自己转数字；返回里可能包含公告日期在今天之后的行（预约披露的报告期），消费时以 `tag_time`/`announce_time` 判断，别当已披露数据。
- tqcenter 通道（`-C tqcenter`）去掉 `ErrorId` 包装、直接是数据；**financial 形状完全不同**：每只证券一个 DataFrame 的 split 形式
  `{"600519.SH": {"index": [0, 1], "columns": ["FN1", "…", "announce_time", "tag_time"], "data": [["36.18", "…"], ["51.53", "…"]]}}`，
  一行一个报告期；其余 kind 只是去掉包装，元素结构不变。

table / csv：gp-one 是字段表（1–2 只时转置成 `field` + 代码列，3 只及以上 `code` + 字段一行一只），`--fields` 生效；
financial 是长表 `code, idx, FN…, announce_time, tag_time`，一行一个报告期，可用；
**gpjy / bkjy / scjy 基本不可用**：一行一个元素，单元格里塞的是整个 `{'Date': …, 'Value': […]}` 的 Python 字符串，
列间对不齐——这三类一律用 json，自己在程序里展开。

## 示例

```bash
# 个股单项数据：发行价、总股本、解禁（程序读）
tdxcli -f json finance query gp-one 688318.SH 000001.SZ --fields GO1,GO2,GO26,GO27

# 专业财务：营收/净利润按报告期，带上报告期数组一起解析
tdxcli -f json finance query financial 600519.SH --fields FN230,FN232,FN95 --start 20240101 --end 20251231

# 个股交易数据：某区间的融资融券
tdxcli -f json finance query gpjy 600519.SH --fields GP03,GP13 --start 20251201 --end 20251215

# 板块交易数据：板块市盈率与涨跌家数
tdxcli -f json finance query bkjy 881355.SH --fields BK5,BK9 --start 20251201 --end 20251215

# 全市场融资余额（scjy 必须给 --fields）
tdxcli -f json finance query scjy --fields SC01,SC03 --start 20251201 --end 20251215
```

## 已知行为

- 不传 `--fields` 时四个要代码的 kind 静默返回空：gp-one/gpjy/bkjy 的代码块是 `null`，financial 只剩 `announce_time`/`tag_time`。都是 exit 0。
- bkjy 传了个股代码（如 `600519.SH`）不报错，返回 `null`；板块指数代码是 `880xxx`/`881xxx`。scjy 的位置参数也被静默忽略：`finance query scjy 600519.SH --fields SC01` 照常返回全市场数据。
- `--report-type` 不校验取值，传错按默认口径返回；实测 `report_time`（默认）与 `tag_time` 结果一致。
- 大段 `0.00` 多半不是真数据：官方文档注明空值一律显示为 0；financial 要求客户端先下载专业财务数据包，gpjy/bkjy/scjy 要求下载股票交易数据包。全 0 时先怀疑数据包没下载。
- 全 A 股 5585 只逐股查询（gp-one 单字段）约 2 秒、14 批自动合并；json 里 `merged_pages` 是批次数，`stock_total` 是总数，核对完整性用这两个键。
