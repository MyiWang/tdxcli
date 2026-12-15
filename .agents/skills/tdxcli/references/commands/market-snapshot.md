# market snapshot —— 实时快照（现价 / 五档 / 内外盘 / 涨跌家数）

封装 `get_market_snapshot_batch`。多只证券时自动分页合并（http 通道每批 400 只），全市场约 5500 只一次能取全。
每只证券返回一个字段字典，实测 25 个字段，含现价、五档买卖价量、内外盘、均价、涨速——盘口（五档）
数据只有这里提供（见 references/data-capability.md）。个股的五档是 5 元素列表；指数没有五档，但带
上涨 / 下跌家数。快照没有当日涨跌幅字段，要涨跌幅用 `market more-info` 的 `ZAF`
（见 references/commands/market-more-info.md）。

## 语法

`tdxcli [全局选项] market snapshot <codes>... [--codes-file 文件] [--fields 字段,…]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `codes` | 与 `--codes-file` 二选一 | 无 | 证券代码，可多只；股票 / 指数 / 板块指数 / ETF 都可，格式见 references/conventions/codes-input.md |
| `--codes-file` | 与 `codes` 二选一 | 无 | 从文件或 stdin（`-`）读代码列表 |
| `--fields` | 否 | 全部 | 字段筛选，逗号分隔；只影响 table/csv，json 永远全字段 |

## 输入

- 代码必须带市场后缀。后缀写错不报错：该代码从 `Value` 里消失，顶层多一条 `Error` 记录（见已知行为）。
- 代码量大（全市场、整板块）走 `--codes-file`；从 `sector stocks` 接管道的写法见 references/conventions/codes-input.md。

## 输出

json（http 通道）：每只证券一个字段字典，值全是字符串，键顺序与请求顺序一致；分页元数据键读数据时跳过即可（见 references/conventions/output-formats.md）：

```json
{
  "ErrorId": "0",
  "StockBatchPaged": true,
  "Value": {
    "688318.SH": {
      "Amount": "16043.97",
      "Average": "57.47",
      "Before5MinNow": "57.45",
      "Buyp": ["57.45", "0.00", "0.00", "0.00", "0.00"],
      "Buyv": ["4", "0", "0", "0", "0"],
      "DownHome": "0",
      "InOutFlag": "2",
      "Inside": "13342",
      "ItemNum": "2192",
      "Jjjz": "0.00",
      "LastClose": "57.55",
      "Max": "57.88",
      "Min": "56.66",
      "Now": "57.45",
      "NowVol": "606",
      "Open": "56.92",
      "Outside": "14575",
      "Sellp": ["57.46", "0.00", "0.00", "0.00", "0.00"],
      "Sellv": ["2", "0", "0", "0", "0"],
      "TickDiff": "0.00",
      "UpHome": "0",
      "Volume": "27916",
      "XsFlag": "2",
      "ZAFPre3": "-3.96",
      "Zangsu": "0.00"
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

- 五档 `Buyp` / `Buyv` / `Sellp` / `Sellv` 是 5 元素列表：下标 0 是买一 / 卖一，依次往后。
- 指数（含板块指数）的这四个字段退化成标量（`"0.00"` / `"0"`），不是列表。
- tqcenter 通道（`-C tqcenter`）没有 `ErrorId` 和分页键包装，顶层直接是 `{代码: {字段: 值}}`。
- 全部字段的含义和单位见 references/fields/snapshot.md。
- table / csv：1–2 只证券时转置成「字段做行、每只证券一列」；3 只及以上是 `code` + 字段的长表。列表单元格压成竖线连接的一个值（csv 不截断）：

```csv
code,Now,LastClose,Buyp
000001.SZ,11.91,11.96,11.91|0.00|0.00|0.00|0.00
600519.SH,1525.00,1539.80,1525.00|0.00|0.00|0.00|0.00
688318.SH,57.45,57.55,57.45|0.00|0.00|0.00|0.00
```

3 只以上又不挑字段时是 25 列宽表，窄终端里会挤成一团——table 模式配 `--fields` 挑列，整表落盘用 csv。

## 示例

```bash
# 两只证券的完整快照，给程序读
tdxcli -f json market snapshot 688318.SH 000001.SZ

# 上证指数：上涨 / 下跌家数看 UpHome / DownHome
tdxcli -f json market snapshot 000001.SH

# 沪深 300 全部成份股的快照，一条管道
tdxcli -f csv sector stocks --market 23 --list-type 0 | tail -n +2 | tdxcli -f json market snapshot --codes-file -

# 给人看的盘口表
tdxcli market snapshot 000001.SZ 600519.SH 688318.SH --fields Now,LastClose,Volume,Buyp,Sellp
```

## 已知行为

- `RefreshTime` 官方文档列为默认返回字段，实测两个通道都不返回，实际是 25 个字段。
- 买二至买五、卖二至卖五可能全是 0：客户端不在该证券的报价界面（或没打开五档）时不推送，官方还注明这些值可能是陈旧的。判断盘口是否可信先看买一 `Buyp[0]`。
- 板块指数（880/881 开头）的 `Inside` / `Outside` 是跌停 / 涨停家数；综合指数（如 `000001.SH`）仍是内外盘手数，`Inside + Outside ≈ Volume`。
- `UpHome` / `DownHome` 个股恒为 0。指数上它统计的是自己那份成份：上证指数只统计沪市（实测 1017/1261，同期全市场 A 股涨跌是 2146/3262），板块指数统计成份股（881355 实测 39/192，与其 232 只成份股的涨跌家数一致）。
- 请求里有取不到的代码（无行情品种、后缀写错）时仍然 exit 0：`Value` 里没有它，顶层多一个 `"Error": {"代码": "get market snapshot failed"}`；全部失败时 `Value` 是 `null`。核对完整性要比 `Value` 的键数和 `stock_total`。
- http 网关忽略 `field_list`（见 references/conventions/channels.md）：`--fields` 写不写，json 都是全部 25 个字段。
