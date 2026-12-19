# formula scan —— 批量公式计算 / 选股扫描

封装 `formula_process_mul_zb` / `formula_process_mul_xg` / `formula_process_mul_exp`。与 `formula indicator` 不同：批量函数自带取数语义，**无需预热两步**，也不吃 `formula_set_data_info` 的设置。两个最该知道的行为：`-k xg` 只返回命中的证券，**没人命中时结果里只剩分页元数据、没有任何证券键——这是正常结果不是错误**；证券数超过 500 只自动分批、每批内服务端 400 只的分页自动合并，命令行长度和单批上限都不用你操心。

## 语法

`tdxcli [全局选项] formula scan <name> [stocks...] [选项]`

代码多时用 `--codes-file`（文件路径或 stdin `-`），写法见 references/conventions/codes-input.md。

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `name` | 是 | — | 公式代码（可用清单查 `formula list`），自动转大写 |
| `stocks` | 与 `--codes-file` 二选一 | 无 | 证券代码，可多只 |
| `--codes-file` | 与 `stocks` 二选一 | 无 | 代码列表文件，`-` 读 stdin |
| `-a` / `--args` | 否 | 空 | 公式参数，纯数字逗号分隔；空 = 默认参数；顺序见 `formula info`（references/commands/formula-info.md） |
| `-k` / `--kind` | 否 | `zb` | `zb` 指标 / `xg` 条件选股（只返回命中）/ `exp` 专家系统 |
| `-P` / `--period` | 否 | `1d` | K 线周期，见 references/constants/kline-params.md |
| `--start` | 否 | 空 | 起始日期 `YYYYMMDD`；与 `--count 0` 配合使用 |
| `--end` | 否 | 空 | 结束日期 `YYYYMMDD` |
| `-c` / `--count` | 否 | 自动 | 喂给公式的 K 线条数：缺省 = 预热引擎自动（250 且不低于最大参数 × 2）；`0` = 按 `--start/--end` 日期区间；`>0` = 最近 n 条；`-1` = 全量 |
| `-d` / `--dividend` | 否 | `none` | 复权，见 references/constants/kline-params.md |
| `--return-count` | 否 | `1` | 每只证券每条线返回几个值；`0` = 全部（与 count 对齐） |
| `--return-date` / `--no-return-date` | 否 | 关 | 返回值是否附带日期 |
| `--xsflag` | 否 | `-1` | 小数位数：`-1` 默认精度，`0~8` 指定；仅 `zb` / `exp` 发给服务端 |

## 输入

- **count 是喂给公式的窗口，决定算得准不准**：递归指标窗口不足时数值就不对（官方口径）。缺省走预热引擎（与 `formula indicator` 同一套逻辑）；要和客户端对数用 `--count -1`。
- `--count >0` 时 `--start/--end` 失效；`--count 0` 才按日期区间取数。
- 选股和指标排行只要最近一个值，`--return-count 1`（默认）就够；要看信号序列才用 `--return-count 0`。

## 输出

json：证券键在**顶层**，与分页元数据混在一起（解析时跳过 `ErrorId` 和元数据键即可）：

```json
{
  "000001.SZ": {"DEA": ["-0.00"], "DIF": ["-0.00"], "MACD": ["-0.01"]},
  "600519.SH": {"DEA": ["-0.24"], "DIF": ["-1.18"], "MACD": ["-1.89"]},
  "ErrorId": "0",
  "StockBatchPaged": true,
  "has_more_stock_batch": false,
  "next_stock_batch_index": 3,
  "stock_batch_count": 3,
  "stock_batch_end_index": 3,
  "stock_batch_start_index": 0,
  "stock_total": 3
}
```

- 元数据键就这批：`ErrorId`、`StockBatchPaged`、`has_more_stock_batch`、`next_stock_batch_index`、`stock_batch_count`、`stock_batch_end_index`、`stock_batch_start_index`、`stock_total`；发生过分批合并时另有 `merged_pages`。
- 加 `--return-date` 后每个值从字符串变成对象：`"DEA": [{"Date": "20261215", "Value": "-0.00"}]`。
- `-k xg` 只返回命中的证券：`{"000301.SZ": {"UP3": ["0", "0", "0", "1", "0"]}}`——最后 `return_count` 个值里至少有一个 `"1"` 才会出现；**无人命中时只剩元数据**。
- table / csv：长表 `code, idx` + 输出线名，一行一个数据点（`idx` 是该证券内的下标）：

```csv
code,idx,DEA,DIF,MACD
000001.SZ,0,-0.00,-0.00,-0.01
688318.SH,0,-0.00,-0.01,-0.01
```

## 示例

```bash
# 两只股票的 MACD 最近值
tdxcli -f json formula scan MACD 688318.SH 000001.SZ --args 12,26,9

# 沪深300 全部成份股连涨 3 天扫描（管道直通）
tdxcli -f csv sector stocks --market 23 --list-type 0 | tail -n +2 | tdxcli -f json formula scan UPN --kind xg --args 3 --codes-file -

# 全市场大列表：带日期的近 5 个信号
tdxcli -f json formula scan UPN --kind xg --args 3 --codes-file all_codes.txt --return-count 5 --return-date

# 指定日期区间、返回全部序列
tdxcli -f json formula scan MACD 688318.SH --args 12,26,9 --count 0 --start 20261201 --end 20261215 --return-count 0
```

## 已知行为

- `-k xg` 无命中：json 只剩分页元数据；table/csv 排不出表，降级为 JSON 并在 stderr 提示。都属正常，见 references/conventions/errors.md。
- 分批合并后 `stock_total` 等 `stock_batch_*` 元数据取自**首个分批**，不代表本次请求的总只数：实测 605 只请求返回 `stock_total: 500`、`merged_pages: 3`。核对结果数直接数带 `.` 的证券键。
- `--return-date` 的值在 table/csv 里是 `{'Date': '…', 'Value': '…'}` 字符串单元格，没法读；要日期一律用 json。
- count 给太小数值会不对：实测 count=2 时 MACD DEA 返回 `-0.00`，count ≥ 250 后稳定为 `-2.83`（与 indicator 全量一致）。
- `--dividend front_ratio` 的结果与 `front` 逐值相同（`back_ratio` 同理等于 `back`）：tqcenter 1.3.6 上等比复权没有生效，数值相对不复权有变化只是因为做了减法复权，见 references/constants/kline-params.md。`formula run-src` 反而不收等比复权，见其已知行为。
- HTTP 网关实测支持 `formula_process_mul_*` 三个方法，默认通道即可。
