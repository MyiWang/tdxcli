# formula info —— 公式详情（参数表 / 输出线）

封装 `formula_get_info`。返回一个公式的入参表和输出线清单，是**决定 `--args` 怎么传、预热给多少、输出里有哪些线**的依据——`formula indicator` / `formula scan` 之前先查它，参数个数、顺序、默认值一次拿全。

## 语法

`tdxcli [全局选项] formula info <code> [--kind zb]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `code` | 是 | — | 公式代码，如 `MACD`；自动转大写；不存在的代码 exit 1（ErrorId=21） |
| `-k` / `--kind` | 否 | `zb` | 公式种类：`zb` 技术指标 / `xg` 条件选股 / `exp` 专家系统；种类不对同样 exit 1 |

## 输入

- 先 `formula list`（见 references/commands/formula-list.md）拿到 acCode，再来查详情；`-k` 要与查清单时的种类一致（`UPN` 在 `xg` 清单里，按默认 `zb` 查就 exit 1）。
- 大小写不敏感，`macd` 会自动转大写。

## 输出

只有 json 一种形状（table/csv 会降级成 JSON，见已知行为）。实测 MACD：

```json
{
  "ErrorId": "0",
  "Value": {
    "Line": [{"LineName": "DIF"}, {"LineName": "DEA"}, {"LineName": "MACD"}],
    "LineNum": 3,
    "Para": [
      {"Default": "12.0000", "Max": "200.0000", "Min": "2.0000", "ParaName": "SHORT"},
      {"Default": "26.0000", "Max": "200.0000", "Min": "2.0000", "ParaName": "LONG"},
      {"Default": "9.0000", "Max": "200.0000", "Min": "2.0000", "ParaName": "MID"}
    ],
    "ParaNum": 3,
    "acCode": "MACD",
    "acName": "平滑异同平均线",
    "isSys": 1
  }
}
```

- `Para` 数组的顺序 = `--args` 里参数的顺序（MACD 即 `--args 12,26,9`）；`Default` 是缺省参数值，`Min` / `Max` 是合法范围。
- `Line` / `LineNum` 是输出线名集合——`formula indicator` 返回的 `Value` 键就是它们（键的先后顺序以实际返回为准）。
- 数值全是带 4 位小数的字符串（`"12.0000"`），拼 `--args` 前自己转成需要的格式。

## 示例

```bash
# MACD 的参数表与输出线
tdxcli -f json formula info MACD

# 一行打印参数名 / 默认 / 最小 / 最大，决定 --args 怎么传
tdxcli -f json formula info KDJ | python -c "import sys,json; v=json.load(sys.stdin)['Value']; print('输出线:', '/'.join(x['LineName'] for x in v['Line'])); [print(p['ParaName'], p['Default'], p['Min'], p['Max']) for p in v['Para']]"

# 条件选股公式 UPN：1 个参数 N（默认 3），输出线 UP3
tdxcli -f json formula info UPN --kind xg
```

## 已知行为

- **table / csv 模式直接降级为 JSON**（stderr 提示「已降级」，stdout 数据完整）：Para / Line 是嵌套字典列表，排不成表，属正常。查公式信息一律用 `-f json` 配合 python 取数。
- 没有批量接口，查多个公式就逐个调。
- `-k` 三种各查各的清单：同一个代码在选股类下可能不存在（exit 1 提示「请检查公式种类或者代码是否正确」）。
- HTTP 网关实测支持该方法，默认通道即可。
