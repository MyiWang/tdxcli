# formula indicator —— 单票指标计算

封装 `formula_zb` / `formula_xg` / `formula_exp`。编排是固定的两步：先按预热条数调 `formula_set_data_info` 喂 K 线，再调公式——单票公式不喂够数据直接算会返回 None，tdxcli 已自动做掉这一步。最该知道的一件事：**返回的是整个预热窗口的序列，不是只有最新值**（默认每条线 250 个值，最新一个在数组末尾）。

## 语法

`tdxcli [全局选项] formula indicator <name> <code> [选项]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `name` | 是 | — | 公式代码，如 `MACD`；自动转大写，`macd` 也收 |
| `code` | 是 | — | 证券代码，单只，如 `688318.SH`，见 references/conventions/codes-input.md |
| `-a` / `--args` | 否 | 空 | 公式参数，纯数字逗号分隔（全角逗号也收），如 `"12,26,9"`；空 = 公式默认参数；最多 16 个，顺序对应 `formula info` 的 Para（见 references/commands/formula-info.md） |
| `-k` / `--kind` | 否 | `zb` | 公式种类：`zb` 技术指标 / `xg` 条件选股 / `exp` 专家系统 |
| `-P` / `--period` | 否 | `1d` | 喂入 K 线的周期，见 references/constants/kline-params.md |
| `-d` / `--dividend` | 否 | `none` | 喂入 K 线的复权，见 references/constants/kline-params.md |
| `--warmup` | 否 | `0` | 预热 K 线条数；`0` = 自动：250 与「最大参数 × 2」取大 |
| `--xsflag` | 否 | `-1` | 小数位数：`-1` 默认精度，`0~8` 指定；仅 `-k zb` 发给服务端 |

## 输入

- 公式名先查清单（references/commands/formula-list.md）：系统公式和本机自编公式（isSys=0）实测都可用，不存在的名字 exit 1。
- `--args` 传几个、什么顺序，以 `formula info` 的 Para 表为准；参数给得不合适不报错，但结果可能是全 null。
- `--warmup` 为什么存在：MACD / KDJ 这类递归指标收敛慢，喂的 K 线不足时前段输出是 None（官方口径：与客户端不一致通常是 K 线数量不足）。默认 250、且不低于最大参数 × 2，一般不用动；要和客户端逐值对数再调大。

## 输出

json：`{"ErrorId":"0","Value":{输出线名:[值…]}}`。每条输出线一个等长数组，长度 = 预热条数，按时间升序、最新值在末尾，值全是字符串。下面是 `MACD --args 12,26,9`（预热 250，`…` 处省略 246 个值）：

```json
{
  "ErrorId": "0",
  "Value": {
    "DEA": ["0.00", "0.11", "…", "-1.94", "-1.88"],
    "DIF": ["0.00", "0.53", "…", "-1.65", "-1.67"],
    "MACD": ["0.00", "0.86", "…", "0.57", "0.44"]
  }
}
```

- 要最新值取 `Value["DEA"][-1]`。数组里可能混着 `null`（预热段无值），怎么避免见已知行为。
- **输出序列不带日期**，末元素对应最后一根已入库 K 线。要逐日「值 + 日期」配对，改用
  `formula scan <name> … --return-count N --return-date`（值对象自带 `Date`，见 references/commands/formula-scan.md），
  或拿 `market trading-dates` 的日期尾部对齐。
- `-k xg`：每条线是 `"0"` / `"1"` 信号序列（如 UPN 只有一条 `UP3`）；`-k exp`：输出线是 `ENTERLONG` / `EXITLONG`。
- table / csv：列式布局，一列一条输出线、没有 code 列，一行一个数据点，**末行是最新值**：

```csv
D,J,K
43.98,43.98,43.98
42.87,36.25,40.66
41.22,31.28,37.90
```

## 示例

```bash
# MACD 全序列（最新值取 [-1]）
tdxcli -f json formula indicator MACD 688318.SH --args 12,26,9

# 递归指标要更长预热时显式给
tdxcli -f json formula indicator KDJ 688318.SH --warmup 500

# 条件选股公式当指标用：连涨 3 天的 0/1 序列
tdxcli -f json formula indicator UPN 688318.SH --kind xg --args 3

# 专家系统的买卖信号线
tdxcli -f json formula indicator CCI 688318.SH --kind exp --args 14

# 给人看的表（标题里会显示实际预热了多少根）
tdxcli formula indicator BOLL 688318.SH --args 20,2
```

## 已知行为

- **不传 `--args` 时部分公式整条线返回 null**（服务端行为）：实测 BOLL / PSY / EMV 全为 null，DKX / TRIX / VR / OBV 前段 null。显式传 `--args` 即恢复正常（如 BOLL `--args 20,2`；开头 19 个 null 是 MA(20) 的正常预热）。
- 显式 `--args` 与缺省参数算出的数值可能不同：MACD@688318.SH 同一时点实测 DEA 为 -1.88（显式 12,26,9）与 -2.83（缺省参数），加大 `--warmup` 也不变。跨命令对数时参数写法要一致。
- 预热条数相对公式窗口太小时，`-k xg` 可能返回空的 `Value`（`{}`，ErrorId 仍为 0，不是报错）：UPN 实测 `--warmup` ≤20 为空、≥30 正常。保持默认 250 即可。
- `--xsflag` 在 `-k xg` 时不会发给服务端（`formula_xg` 没有该参数），传了也不报错。
- HTTP 网关实测支持 formula 域全部方法（含预热用的 `formula_set_data_info`），默认通道即可，不用 `-C tqcenter`。
