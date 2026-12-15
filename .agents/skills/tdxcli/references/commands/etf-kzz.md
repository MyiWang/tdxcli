# etf kzz —— 可转债信息（转股价、条款、评级、溢价率）

封装 `get_kzz_info`。传一只可转债代码，返回转股/赎回/回售条款、评级、正股与转债现价、溢价率等约 25 个字段，
字段含义见 references/fields/kzz.md。最该知道的一件事：**需要客户端先下载可转债数据包**，
没下载时 http 通道返回 `{"ErrorId": "0", "Value": []}`、exit 0，像成功其实没数据。

## 语法

`tdxcli [全局选项] etf kzz <可转债代码> [--fields 字段,…]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `code` | 是 | — | 可转债代码，必须带市场后缀，如 `113050.SH`、`123039.SZ`；格式不合法 exit 2 |
| `--fields` | 否 | 全部 | 字段名逗号分隔（如 `ZGPrice,KZZPrice,KZZYj`），空 = 全部；可用字段见 references/fields/kzz.md |

## 输入

- 可转债代码：`11xxxx.SH` 沪市、`12xxxx.SZ` 深市；后缀表见 references/constants/market-suffix.md。
- 返回空先补数据：在客户端里下载可转债数据后重试本命令。
- 要查多只转债不要循环本命令，用批量版：`call get_kzz_info_batch`，透传写法见 references/call/etf.md。

## 输出

数据本体是扁平字段字典，值全是字符串。官方样本（`123039.SZ`，节选）：

```json
{
  "KZZCode": "123039",
  "HSCode": "300577",
  "ZGPrice": "29.15",
  "ForceRedeem": "37.90",
  "PutBack": "20.41",
  "EndDate": "20251226",
  "KZZScore": "A+",
  "HSScore": "A+",
  "ZGRate": "1.15"
}
```

- http 通道外层套 `{"ErrorId": "0", "Value": <数据>}` 包装（空数据时实测 `Value` 是 `[]`）；带数据时 `Value` 里是字典还是单元素列表，本机因缺数据包未能核实，解析时两形状都兼容一下。
- 官方样本里市场键是小写 `setcode`，评级是 `A+` 这类字符串，日期形如 `20251226`，无数据的字段段是 `0`。
- table / csv：扁平字典转 `key, value` 两列；`--fields` 在这里生效。

## 示例

```bash
# 单只转债全字段（前提：客户端已下载可转债数据包）
tdxcli -f json etf kzz 123039.SZ

# 只看转股价与溢价率
tdxcli -f json etf kzz 113050.SH --fields ZGPrice,KZZPrice,AGPrice,KZZYj,ZGValue

# 给人看
tdxcli etf kzz 113050.SH

# 多只转债：走批量透传，别循环本命令
tdxcli -f json call get_kzz_info_batch --params-json '{"stock_list": ["123071.SZ", "123072.SZ"]}'
```

## 已知行为

- 客户端没下载可转债数据包时，http 通道 `Value` 是 `[]`、exit 0，不报错；判断数据包是否装了就看它是不是空列表。
- tqcenter 通道在缺数据包时返回 `{}`，告警「获取可转债信息异常」在 stderr。两个通道都不报错，判断数据包是否装了看 http 通道的 `Value` 是不是空列表。
- `--fields` 的字段过滤效果因本机无数据未能实跑核实；官方文档注明传空返回全部。
- `RealValue`（纯债价值）、`ExpireYield`（到期收益率）官方标注「暂无」，拿到全 0 属正常。
