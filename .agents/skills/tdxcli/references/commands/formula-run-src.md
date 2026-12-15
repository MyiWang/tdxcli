# formula run-src —— 运行临时公式源码

封装 `formula_by_src`。把公式源码直接发给服务端批量计算，**公式仅本次调用生效**，不写进客户端公式管理器。适合系统公式清单里没有、或要自定义输出线的一次性计算。返回形状与 `formula scan` 相同（证券键在顶层、无需预热、>500 只自动分批）。

## 语法

`tdxcli [全局选项] formula run-src '<src>' [stocks...] [选项]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `src` | 是 | — | 临时公式源码，如 `'UP3:UPNDAY(CLOSE,3);'`；多条输出线用 `;` 分隔 |
| `stocks` | 与 `--codes-file` 二选一 | 无 | 证券代码，可多只 |
| `--codes-file` | 与 `stocks` 二选一 | 无 | 代码列表文件，`-` 读 stdin |
| `-k` / `--kind` | 否 | `zb` | 公式类型：`zb` 技术指标 / `xg` 条件选股（只返回命中）/ `exp` 专家系统 |
| `-P` / `--period` | 否 | `1d` | K 线周期，见 references/constants/kline-params.md |
| `--start` | 否 | 空 | 起始日期 `YYYYMMDD` |
| `--end` | 否 | 空 | 结束日期 `YYYYMMDD` |
| `-c` / `--count` | 否 | `0` | **与 scan 不同：默认 0 = 按 `--start/--end` 日期区间取数**（两者都不传等同全量）；`>0` = 最近 n 条；`-1` = 全量 |
| `--return-count` | 否 | `1` | 每只证券每条线返回几个值；`0` = 全部 |
| `--return-date` / `--no-return-date` | 否 | 关 | 返回值是否附带日期 |
| `--xsflag` | 否 | `-1` | 小数位数：`-1` 默认精度，`0~8` 指定 |
| `-d` / `--dividend` | 否 | `none` | 复权；等比复权见已知行为与 references/constants/kline-params.md |

## 输入

- 源码是通达信公式语言：`线名:表达式;` 定义一条输出线，**输出线名就是冒号前的标识符**，多条线用 `;` 分隔；`中间量:表达式;` 用 `:=`（如 `M1:=MA(CLOSE,5);`），中间量不出现在输出里。
- bash 里源码用**单引号**包起来：表达式里的括号、分号原样传递，不会被 shell 展开。
- count 语义同官方文档：数值要和客户端对得上就得喂足 K 线（递归指标收敛问题同 scan）；`--count` 缺省 0 走日期区间，不传日期等同全量。

## 输出

json：与 `formula scan` 同形——顶层证券键 + 分页元数据混在一起：

```json
{
  "688318.SH": {"L1": ["57.45"], "L2": ["58.27"]},
  "ErrorId": "0",
  "StockBatchPaged": true,
  "has_more_stock_batch": false,
  "next_stock_batch_index": 1,
  "stock_batch_count": 1,
  "stock_batch_end_index": 1,
  "stock_batch_start_index": 0,
  "stock_total": 1
}
```

- `--return-date` 后每个值变成对象：`"L1": [{"Date": "20261215", "Value": "57.45"}]`。
- `-k xg` 只返回命中的证券：实测 `B:CROSS(MA(CLOSE,5),MA(CLOSE,10));` 在沪深300 命中 15 只，每只形如 `{"B": ["1.00"]}`。
- table / csv：长表 `code, idx` + 输出线名，列顺序 = 源码里输出线的书写顺序（实测 L1、L2）：

```csv
code,idx,L1,L2
688318.SH,0,57.45,58.27
```

## 示例

```bash
# 连涨 3 天
tdxcli -f json formula run-src 'UP3:UPNDAY(CLOSE,3);' 688318.SH 000001.SZ

# 两条输出线：收盘价和 5 日均线
tdxcli -f json formula run-src 'L1:C;L2:MA(CLOSE,5);' 688318.SH

# 自定义选股：5 日金叉 10 日，扫沪深300（管道直通）
tdxcli -f csv sector stocks --market 23 --list-type 0 | tail -n +2 | tdxcli -f json formula run-src 'B:CROSS(MA(CLOSE,5),MA(CLOSE,10));' --kind xg --codes-file -

# 指定区间返回全部序列（count 0 走日期区间），带日期
tdxcli -f json formula run-src 'L1:C;' 688318.SH --start 20261201 --end 20261215 --return-count 0 --return-date
```

## 已知行为

- **等比复权实测不被 http 网关接受**：`--dividend front_ratio` / `back_ratio` 报 exit 1、ErrorId=10「count, dividend_type, xsflag或formula_type入参错误」（官方文档写 formula_by_src 支持 3/4，网关未放行）。要等比复权用 `formula scan` 或 `formula indicator`（实测有效）。str↔int 映射见 references/constants/kline-params.md。
- 中间变量名不能撞内置名：`'V:=MA(CLOSE,5);A:V;'` 报 exit 1「变量 V 与函数名重复!」（ErrorId=9），换名字（如 M1）即正常。docs/14 有「formula_by_src 不支持 `:=`」的说法，http 网关实测 `:=` 可用。
- 编译失败 exit 1 ErrorId=9，`Error` 文本里有公式引擎的原始报错（含错误句与位置），照着改源码。
- 官方文档注明：个别证券计算失败时该证券不出现在结果里，原因放在顶层 `Error` 键（ErrorId 仍为 0）。
- HTTP 网关实测支持 `formula_by_src`，默认通道即可。
