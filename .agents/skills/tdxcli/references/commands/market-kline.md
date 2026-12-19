# market kline —— 历史 K 线

封装 `get_market_data`。多只证券时自动分页合并，取完所有页才输出；证券数量不受命令行长度限制。

## 语法

`tdxcli [全局选项] market kline <codes>... [--codes-file 文件] [选项]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `codes` | 与 `--codes-file` 二选一 | 无 | 证券代码，可多只；格式见 references/conventions/codes-input.md |
| `--codes-file` | 与 `codes` 二选一 | 无 | 从文件或 stdin（`-`）读代码列表 |
| `-P` / `--period` | 否 | `1d` | 周期：`1m` `5m` `15m` `30m` `1h` `1d` `1w` `1mon` `1q` `1y`，见 references/constants/kline-params.md |
| `--start` | 否 | 空 | 起始日期 `YYYYMMDD`；空 = 不限 |
| `--end` | 否 | 空 | 结束日期 `YYYYMMDD`；空 = 至今 |
| `-c` / `--count` | 否 | `-1` | 每只证券返回条数；`-1` = 全量，正整数 = 最近 n 条 |
| `-d` / `--dividend` | 否 | `none` | 复权：`none` `front` `back` `front_ratio` `back_ratio`。算涨跌幅、波动率、回测一律用 `none`，原因见「已知行为」 |
| `--fields` | 否 | 全部 | 字段筛选，逗号分隔；只影响 table/csv |
| `--fill-data` / `--no-fill-data` | 否 | 开启 | 多只证券一起取时是否向后填充空缺 |

## 输入

- 证券代码必须带市场后缀（`688318.SH`）。后缀写错不报错，只返回 0 条。
- `--start`、`--end`、`--count` 的组合语义（来自官方文档）：
  - `--count -1`（默认）：给了起止日期取区间内全部；只给 `--start` 则从起始日取到今天；都不给取全部本地数据。
  - `--count N`：从结束日期（默认今天）往前取 N 条，`--start` 无效。
- 分钟线需要客户端有对应周期的数据。全部分钟线可能超过单次 240000 条上限，按证券或日期分批。

## 输出

json（http 通道）：顶层是元数据，数据在 `Value` 里。每只证券一个字段字典，每个字段是等长数组：

```json
{
  "ErrorId": "0",
  "KlinePaged": true,
  "KlineTotal": {"688318.SH": 3},
  "Value": {
    "688318.SH": {
      "Amount": ["26300.11", "20259.72", "16043.97"],
      "Close": ["58.03", "57.55", "57.45"],
      "Date": ["20261211", "20261214", "20261215"],
      "ErrorId": "0",
      "ForwardFactor": ["1.000000", "1.000000", "1.000000"],
      "High": ["58.96", "59.10", "57.88"],
      "Low": ["57.30", "56.75", "56.66"],
      "Open": ["58.50", "58.70", "56.92"],
      "Time": ["0", "0", "0"],
      "VolInStock": ["0", "0", "0"],
      "Volume": ["4531740.00", "3500084.00", "2791682.00"]
    }
  },
  "has_more": false,
  "stock_page_count": 1,
  "stock_page_size": 100,
  "stock_total": 1
}
```

- 数组按时间升序、下标对齐：`Close[i]` 是 `Date[i]` 那根 K 线的收盘价，最新一根在末尾。
- 值全是字符串，参与计算前自己转数字。字段含义和单位见 references/fields/kline.md。
- 没取到数据的证券（后缀写错、客户端没下载该品种）仍占一个键：`KlineTotal` 里是 0，数据块里只有 `ErrorId` 和一个空的 `Value: []`，没有字段数组。非 0 值**不代表实际返回根数**（实测全量 1610 根时返回 12001），判断条数以字段数组长度为准。
- `--fields` 对 json 不起作用，`Value` 里永远是全部字段。
- tqcenter 通道（`-C tqcenter`）形状不同：`{"Close": {"index": [日期时间…], "columns": [代码…], "data": [[…]]}, "Open": {…}, …}`。每个字段一个 DataFrame 的 split 形式，`data` 每行一个时间点、每列一只证券；值是数字，日期形如 `2026-12-11 00:00:00`。

多只证券时网关分页返回，CLI 合并后输出，顶层元数据的含义：

| 键 | 含义 |
|---|---|
| `Value` | 各页证券合并在一起，键数就是返回的证券数 |
| `KlineTotal` | 同样跨页合并，覆盖全部返回的证券 |
| `stock_total` | 请求列表的长度（列表里有重复代码时比 `Value` 的键数大） |
| `merged_pages` | 实际取了几页，只在发生过合并时出现 |
| `has_more` | 取完才输出，恒为 `false`；取不完时命令 exit 1，不会带着 `true` 输出部分数据 |
| `stock_page_count` `stock_page_size` `stock_page_index` | 只描述第一页，不要拿它们判断完整性 |

table / csv：长表，一行一根 K 线，列是 `code, idx` + 字段。

```csv
code,idx,Amount,Close,Date,ForwardFactor,High,Low,Open,Time,VolInStock,Volume
688318.SH,0,26300.11,58.03,20261211,1.000000,58.96,57.30,58.50,0,0,4531740.00
688318.SH,1,20259.72,57.55,20261214,1.000000,59.10,56.75,58.70,0,0,3500084.00
```

`idx` 是该证券内的下标，0 是最早一根。传 `--fields Date,Open,Close` 时列变成 `code, idx, Date, Open, Close`，顺序跟书写一致。

## 示例

```bash
# 最近 20 个交易日的 K 线，给程序读
tdxcli -f json market kline 688318.SH --count 20

# 多只证券、指定区间，落盘 CSV 给 Excel
tdxcli -f csv -o kline.csv market kline 688318.SH 000001.SZ --start 20261201 --end 20261215

# 5 分钟线最近 3 根
tdxcli -f json market kline 688318.SH -P 5m --count 3

# 算收益率：不复权价 + 同一次响应里的 ForwardFactor（等比前复权价 = 不复权价 × ForwardFactor）
tdxcli -f json market kline 600519.SH --dividend none --start 20100101

# 沪深300 全部 300 只从 2010 年起的日线（实测 100 次分页请求、约 3 分钟；嫌慢就按每批 50 只切开并行）
tdxcli -f csv sector stocks --market 23 --list-type 0 | tail -n +2 \
  | tdxcli -f json -o hs300.json market kline --codes-file - --start 20100101

# 给人看的表
tdxcli market kline 688318.SH --count 5 --fields Date,Open,High,Low,Close,Volume
```

## 已知行为

- **每页返回几只不固定。** 网关按单次请求的数据量决定每页几只：`--count 3` 这类轻请求每页 100 只；300 只全量日线实测每页只有 3 只，要连续请求 100 次、约 3 分钟。CLI 会取完所有页再输出；中途取不完（网关不按翻页参数前进、还有更多数据却到不了等）会 exit 1 并说明原因，不会静默返回部分数据。大列表嫌慢，自己按每批 50 只左右切开并行跑。
- **取完后按请求清单核对。** 有证券整个没出现在 `Value` 里时，stderr 提示 `[警告] 请求 300 只，返回 150 只；未返回：…`（最多列 20 个代码，再多只报总数），退出码仍是 0，stdout 里的数据照常可用。
- **`front` / `back` 是减法复权，不能直接拿来算涨跌幅。** tdx 的前复权对现金分红做减法、后复权做加法：除了除权除息日，复权价的日涨跌幅每天都和不复权对不上，分红越高偏差越大。分红高、历史长的股票前复权还会穿过 0（600519.SH 全量 6067 根里 3617 根收盘为负，首日收盘 −338.80），穿过 0 之后的涨跌幅没有意义。
- **`front_ratio` / `back_ratio` 目前与 `front` / `back` 逐值相同。** tqcenter 1.3.6 上实测（2026-12-19），`market kline`、`formula scan`、`formula indicator` 三个入口、http 与 tqcenter 两个通道都一样，等比复权没有生效。复权结果里出现 ≤0 的价格时 CLI 会在 stderr 警告；没有警告不代表它就是等比的。
- **算收益率、波动率、最大回撤、技术指标，用 `--dividend none`。** 不复权价乘上同一根 K 线的 `ForwardFactor` 就是等比前复权价：除权除息日之外的日涨跌幅与不复权完全一致，也不会出现负价。实测 30 只沪深300成分股的 `ForwardFactor` 与「按分红记录逐次累乘」的结果吻合（最大相对误差 3.4e-4）。例外是除权日落在停牌期内的股票，因子会漏算其中一次（600519.SH 2006-05 停牌期间的 10 转 10 没有计入，停牌前的因子偏大一倍），用到这类股票时按 `call get_divid_factors` 的分红记录自己算。
- **前复权是相对取数窗口算的。** `--count 3 --dividend front` 取回的 3 根价格与不复权完全一样，`ForwardFactor` 全是 0。要与客户端的前复权数值对上，取全量（`--count -1`）。
- 不传 `--fields` 时 http 通道的字段顺序是字母序（Amount, Close, Date, …），不是时间在前的习惯顺序。
- 每只证券的数据块里混着一个标量 `ErrorId`，遍历字段时跳过它。
