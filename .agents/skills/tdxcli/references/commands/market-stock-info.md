# market stock-info —— 证券基本信息（名称 / 股本 / 财务摘要 / 行业归属）

封装 `get_stock_info`。一次返回 62 个**静态**字段：证券名称、交易单位、最小报价单位、
是否 ST / 两融标的 / 沪深股通 / 含可转债、总股本与流通股本（万股）、30 多个财务摘要指标（万元）、
每股指标、上市日期、通达信行业与地域、ETF 的跟踪标的。单只查询；多只要用
`call get_stock_info_batch`（见 references/call/market.md）。

它和 `market more-info` 是互补的两个字段集，不是包含关系：股本结构、上市日期、行业归属在这里，
估值、市值、52 周高低、连板统计在 more-info（见 references/commands/market-more-info.md）。
哪个需求该用哪个字段，先查 references/data-capability.md。

## 语法

`tdxcli [全局选项] market stock-info <code> [--fields 字段,…]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `code` | 是 | — | 证券代码，单只，如 `688318.SH`；多只用 `call get_stock_info_batch` |
| `--fields` | 否 | 全部 | 字段筛选，逗号分隔；只影响 table/csv，json 永远全字段 |

## 输入

- 代码必须带市场后缀，格式见 references/conventions/codes-input.md。指数、ETF、板块指数也能查。
- 拿不到基本信息的代码（后缀写错、可转债等）不返回空结果而是直接报错，见已知行为。

## 输出

json：顶层就是扁平字段字典（没有 `Value` 包装），62 个字段加一个 `ErrorId`，值全是字符串。下面节选常用字段：

```json
{
  "ActiveCapital": "35856.73",
  "BelongHS300": "0",
  "DelayMin": "0",
  "ErrorId": "0",
  "Fz": ["570", "690", "780", "900", "900", "900", "900", "900"],
  "HSStockKind": "4",
  "J_start": "20200427",
  "J_zgb": "35856.73",
  "MinPrice": "0.01",
  "Name": "财富趋势",
  "Unit": "100",
  "XsFlag": "2",
  "blockzscode": "881355",
  "rs_hyname": "软件服务",
  "tdx_dyname": "深圳板块",
  "underly_code": "",
  "underly_setcode": "0"
}
```

- 全部字段的含义和单位见 references/fields/stock-info.md。股本单位是万股，财务单位是万元。
- `Fz` 是 8 元素列表：前 4 个是开收市时间的分钟数（570=09:30、690=11:30、780=13:00、900=15:00），其余 4 个 A 股固定为 900。
- 键的顺序两个通道不同（tqcenter 把 `ErrorId` 排在最前，其余按服务端固定顺序），遍历时不要依赖顺序。
- table / csv：两列 `key, value`，`--fields` 在这里生效；列表值压成竖线连接的一个单元格。

## 示例

```bash
# 基本信息，给程序读
tdxcli -f json market stock-info 688318.SH

# 给人看：股本、上市日期、行业
tdxcli market stock-info 688318.SH --fields Name,J_zgb,ActiveCapital,J_start,rs_hyname

# ETF 的跟踪指数
tdxcli -f json market stock-info 510300.SH | python -c "import sys,json; d=json.load(sys.stdin); print(d['underly_setcode'], d['underly_code'])"

# 交易属性速览
tdxcli market stock-info 000001.SZ --fields Name,Unit,MinPrice,BelongRZRQ,BelongHSGT,IsSTGP,HSStockKind
```

## 已知行为

- 指数、ETF、板块指数也返回同样的 62 个字段，股本财务类是 0 或占位值；品种类型看 `HSStockKind`
  （0=指数、7=基金）。ETF 的跟踪标的在 `underly_setcode` / `underly_code`（510300.SH → 市场 1、指数 000300）。
- 取不到的代码：http 通道 exit 1，报 `tdx 返回协议错误 code=-32002: 底层RPC返回空数据`；
  tqcenter 通道 exit 0 返回 `{}`，tqcenter 的告警 `获取详情错误: server return none` 在 stderr。
  可转债（113050.SH）实测就属于这类：两个通道都拿不到它的基本信息。
- http 网关忽略 `field_list`（见 references/conventions/channels.md）：`--fields` 只影响 table/csv，
  json 永远是全部 62 个字段。
- 与批量版的差异：官方文档注明 `get_stock_info_batch` 对不同品种只返回其中一部分字段；
  单只版实测各品种都返回全部 62 个字段。
