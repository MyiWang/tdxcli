# trade query —— 账户只读查询（资产 / 委托 / 持仓 / 历史成交）

查资金账户的资产、当日委托、持仓和历史成交。内部是两步编排：先调 `stock_account` 用资金账号换句柄，
再用句柄调对应的 `query_stock_*` 方法。**只读，不下单**：CLI 刻意不封装任何交易执行函数，
`order_stock` / `cancel_order_stock` 不存在对应子命令。

前提：资金账号已在通达信客户端登录。没登录的账号查不了，报 exit 1
`stock_account 失败: 资金账户未登录或不存在。`——先去客户端登录再跑。

## 语法

`tdxcli [全局选项] trade query <kind> -a <资金账号> [选项]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `kind` | 是 | — | 查询种类：`asset` 资产 / `orders` 当日委托 / `positions` 持仓 / `history` 历史成交 |
| `-a` / `--account` | 是 | — | 资金账号（须已在通达信客户端登录），对全部 kind 生效 |
| `--account-type` | 否 | `STOCK` | 账号类型：`STOCK` / `CREDIT` / `FUTURE` / `OPTION` / `HKUS`，对全部 kind 生效 |
| `--code` | 否 | 空 | 证券代码过滤，**仅 `orders` / `history` 生效**；须带市场后缀 |
| `--cancelable-only` | 否 | 关闭 | 仅查可撤委托，**仅 `orders` 生效** |

`asset` / `positions` 只认账号；`orders` / `history` 额外接受 `--code`。给不支持的 kind 传这些选项
不报错，但不起作用。

## 输入

- kind、账号类型、`--code` 格式、账号非空这些校验**全部发生在联网之前**：写错了 exit 2，
  根本不会向客户端发请求，放心试错。
- `history` 的 `--code` 必须指定一只证券（官方口径：stock_code 为空时返回 `[]`）；要成交记录，
  别忘了带 `--code`。
- 期货通版本的期货账号必须显式 `--account-type FUTURE`（官方文档）。

## 输出

json：`asset` 是一个扁平字段字典；其余三个是字典列表，每笔委托 / 每只持仓 / 每笔成交一条记录。
**以下形状与样例均来自官方文档，未对真实账户实跑。**

`asset`（官方样本，`ErrorId` 在字典内部）：

```json
{
  "Currency": "人民币",
  "Balance": "30234.070",
  "Cash": "30234.070",
  "Asset": "1233041.070",
  "MarketValue": "1201690.000",
  "ErrorId": "0"
}
```

`orders`（官方样本，节选）：

```json
[
  {"Wtbh": "48957", "Code": "688318.SH", "Time": "93605", "BSFlag": -1, "KPFlag": 0,
   "WTFS": 0, "Status": 0, "WtPrice": "125.000", "CjPrice": "0.000", "CjVol": "0", "WtVol": "1000"}
]
```

`positions`（官方样本，节选）：`[{"Code": "000001.SZ", "Cbj": "10.693", "TotalVol": "100", "CanUseVol": "100"}, …]`

`history`（官方样本）：

```json
[
  {"Date": "20260318", "Time": "150008", "Code": "688318.SH", "Name": "财富趋势",
   "BSFlag": 0, "CjPrice": "117.390", "CjVol": "2000"}
]
```

- 字段含义与状态码见字段字典：asset → references/fields/trade-asset.md、orders →
  references/fields/trade-orders.md、positions → references/fields/trade-positions.md、
  history → references/fields/trade-history.md。委托状态与买卖标志的取值见 references/constants/trade-constants.md。
- table：`asset` 渲染成 `key, value` 两列；其余渲染成长表（表头为所有字段的并集），
  标题是 `账户查询 <kind>（<账号> / <账号类型>）`。

## 示例

把 `<资金账号>` 换成已在通达信客户端登录的账号：

```bash
# 资产：余额 / 可用 / 总市值
tdxcli -f json trade query asset -a <资金账号>

# 当日委托
tdxcli -f json trade query orders -a <资金账号>

# 只看还没成交、可以撤的委托
tdxcli -f json trade query orders -a <资金账号> --cancelable-only

# 持仓明细
tdxcli -f json trade query positions -a <资金账号>

# 某只股票的历史成交（history 必须带 --code）
tdxcli -f json trade query history -a <资金账号> --code 688318.SH
```

## 已知行为

- **红线：CLI 不封装下单 / 撤单。** 用户要求下单或撤单时，明确告知超出本工具边界，不要建议用
  `call` 透传 `order_stock` / `cancel_order_stock` 绕过；交易类常量仅作查阅（references/constants/trade-constants.md）。
- **输出含账户敏感信息**（资金账号、资产、持仓、成交），贴给用户看或写报告时注意脱敏；
  table 标题里也带账号。
- 账号未登录或不存在 → exit 1 `stock_account 失败: 资金账户未登录或不存在。`（实跑验证：
  任意未登录账号都触发同一报错）；句柄返回 ≤ 0 时报 exit 1 提示句柄无效。
- `--account-type` 不合法、kind 不合法、`--code` 缺后缀都 exit 2 且不碰账户（联网前校验，实跑验证）：
  ```
  [错误 exit=2] 未知查询种类: badkind，可选: asset, orders, positions, history
  [错误 exit=2] 账号类型不合法: 'BAD'，可选: STOCK/CREDIT/FUTURE/OPTION/HKUS
  [错误 exit=2] --code 格式不合法: '688318'，应为 代码.市场，如 688318.SH / 600000.SZ
  ```
- 委托查询只能查当日委托（官方口径）；撤单记录的 `CjVol` / `WtVol` 为负值，统计买卖数量时留意。
- `history` 不带 `--code` 时按官方口径返回空列表 `[]`，exit 0 不报错——空结果先想到漏传 `--code`。
- 返回形状未对真实账户实跑，字段集与样例来自官方文档 docs/09（资产 / 委托 / 持仓 / 历史成交四章）。
