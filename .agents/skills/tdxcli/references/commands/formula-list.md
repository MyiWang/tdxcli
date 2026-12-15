# formula list —— 公式列表

封装 `formula_get_all`。返回当前客户端可用的公式清单：**系统缺省公式（isSys=1）+ 本机自编公式（isSys=0）**，用途是**先查有哪些公式名可用**，再拿 `acCode` 去调 `formula info` / `formula indicator` / `formula scan`。

## 语法

`tdxcli [全局选项] formula list [--kind zb|xg|exp]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `-k` / `--kind` | 否 | `zb` | 公式种类：`zb` 技术指标 / `xg` 条件选股 / `exp` 专家系统 |

## 输入

- 三种清单分开维护：技术指标在 `zb`、选股公式在 `xg`、专家系统在 `exp`；同名 acCode 可在多个种类出现（如 `MACD` 同时在 `zb` 和 `exp` 清单里，后者叫「MACD专家系统」）。后续 `formula info` / `indicator` / `scan` 的 `-k` 要与查清单时用的种类一致。

## 输出

json：`{"ErrorId":"0","Value":[{...}, …]}`，`Value` 是公式条目数组：

```json
{
  "ErrorId": "0",
  "Value": [
    {"acCode": "MA", "acName": "均线", "isSys": 1},
    {"acCode": "MA2", "acName": "均线", "isSys": 1},
    {"acCode": "ABI", "acName": "绝对广量指标", "isSys": 1}
  ]
}
```

- 每条三个键：`acCode` 公式代码（传给公式命令的名字）、`acName` 中文名（可为空）、`isSys` 是否系统公式。
- 实测条数：`zb` 242（其中 13 条 isSys=0）、`xg` 112（4 条 isSys=0）、`exp` 15（全部 isSys=1）——清单很长，别直接看，用 `-f json` 配合 python 过滤。
- isSys=0 的条目是**本机客户端里的自编公式**：acCode 甚至可以是中文（实测清单里有 `涨停池`、`右侧选股`），照原样引用即可。
- table / csv：长表三列 `acCode, acName, isSys`，一行一条公式。

## 示例

```bash
# 有哪些技术指标
tdxcli -f json formula list

# 有哪些条件选股公式
tdxcli -f json formula list --kind xg

# 按中文名找公式（含「连」字的）
tdxcli -f json formula list | python -c "import sys,json; [print(x['acCode'], x['acName']) for x in json.load(sys.stdin)['Value'] if '连' in x['acName']]"

# 每种公式各有多少个
tdxcli -f json formula list --kind exp | python -c "import sys,json; print(len(json.load(sys.stdin)['Value']))"

# 只看本机自编公式（isSys=0）
tdxcli -f json formula list | python -c "import sys,json; [print(x['acCode'], x['acName']) for x in json.load(sys.stdin)['Value'] if not x['isSys']]"
```

## 已知行为

- 官方文档说本方法返回「系统缺省公式」，网关实测连**本机用户公式**（isSys=0）一起返回；这些公式实测能直接用于 `formula indicator` / `formula scan` / `formula info`（如 ZXMACD）。要不要用某个自编公式，先 `formula info` 看它的参数表。
- 名字大小写不敏感：formula 命令统一把公式名转大写，清单里的大写 acCode 照抄即可；中文 acCode 原样传。
- HTTP 网关实测支持该方法，默认通道即可。
