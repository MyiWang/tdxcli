# call —— 兜底透传任意 tq.* 方法

把 `method + params` 原样发给当前通道（http 或 tqcenter），封装命令没覆盖的能力全靠它。
最该知道的一件事：**参数名以 Python 版签名为准**（各方法官方文档的「输入参数」表），不是 CLI 参数；
http 网关只开放了一部分方法，报 `MCP不支持该tqcenter方法名`（exit 1）就换 `-C tqcenter`。
常用方法已有专用命令或透传目录，先查 references/data-capability.md 别急着裸调。

## 语法

`tdxcli [全局选项] call <method> [-p k=v ...] [--params-json <json 或 ->]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `method` | 是 | — | tq 函数名，如 `get_market_data`、`get_trading_dates`；只查格式（字母开头的字母数字下划线），不查是否存在 |
| `-p` / `--param` | 否 | 无 | 单个参数 `k=v`，可重复；`k` 后面的内容按第一个 `=` 切开，`v` 先按 JSON 解析，失败则当原样字符串（见「输入」） |
| `--params-json` | 否 | 空 | 完整参数 JSON 对象，如 `'{"stock_list":["688318.SH"]}'`；传 `-` 从 stdin 读，绕开命令行长度限制；`-p` 同名键覆盖它 |

`-p` 与 `--params-json` 可同时用：先整个收下 JSON 对象，再逐条套用 `-p`，所以 `-p` 是精细覆盖的手段。

## 输入

**`-p` 的值先按 JSON 解析（`json.loads`），失败才当原样字符串**，所以：

| 想传什么 | 写法 | 结果 |
|---|---|---|
| 数字 | `-p count=3` | int `3` |
| 布尔 | `-p cancelable_only=true` | `True` |
| 列表 | `-p 'stock_list=["688318.SH","000001.SZ"]'` | 字符串数组 |
| 普通字符串 | `-p stock_code=688318.SH`、`-p period=1d` | 纯字母数字不是合法 JSON，原样当字符串 |
| 看着像数字/布尔的字符串 | `-p count='"3"'`、`-p flag='"true"'` | 给值套一层 JSON 引号 |

注意 `null`、`true`、`false`、纯数字都会被 JSON 吃掉；`007` 这种前导零不是合法 JSON，反而保留为字符串。
拿不准解析结果时，宁可显式加 JSON 引号。

参数名从哪来：

| 域 | 透传目录文件 | 内容 |
|---|---|---|
| 通用 | references/call/general.md | 版本、刷新缓存、检索证券、订阅行情、发消息或文件到客户端 |
| 行情 | references/call/market.md | 分红送配、新股申购、所属板块、每日股本、批量价量、日线资金统计、涨跌停数据、批量基本信息 |
| 财务 | references/call/finance.md | 按指定报告期或日期取数的 by_date 变体 |
| 板块与自选股 | references/call/sector.md | 分类成份股、板块代码、自定义板块读写、股票标记 |
| ETF/可转债 | references/call/etf.md | ETF 跟踪信息、可转债信息及批量版 |
| 公式 | references/call/formula.md | 按文件跑公式、读写公式、给公式引擎喂数据等底层接口 |
| 交易 | references/call/trade.md | 账户句柄与查询；下单、撤单不调用 |

http 网关的少量参数名差异（如财务族 `table_list`）见 references/conventions/channels.md。

## 输出

服务端返回原样数据，按全局 `--format` 渲染（json 无损，table/csv 按形状排布，规则见 references/conventions/output-formats.md）。
http 通道多数响应带 `ErrorId` / `Value` 包装，json 里保留这些包装键。

`get_trading_dates`（http 通道）：

```json
{
  "Date": [
    "20261211",
    "20261214",
    "20261215"
  ],
  "ErrorId": "0"
}
```

`get_stock_info -p stock_code=688318.SH`：扁平字段字典，实测 63 个键（字母序），节选：

```json
{
  "ActiveCapital": "35856.73",
  "BelongHS300": "0",
  "BelongHSGT": "1",
  "ErrorId": "0"
}
```

## 示例

```bash
# 最近 3 个交易日
tdxcli -f json call get_trading_dates -p count=3

# 单只证券基本信息；值含 = 或空格时给整个 k=v 加引号
tdxcli -f json call get_stock_info -p stock_code=688318.SH

# K线：列表参数用 JSON 数组写法
tdxcli -f json call get_market_data -p 'stock_list=["688318.SH"]' -p count=5 -p period=1d

# 大列表走 stdin（绕开约 32KB 命令行上限）
echo '{"stock_list":["688318.SH"]}' | tdxcli -f json call get_market_snapshot_batch --params-json -

# http 网关没开放的方法：换 tqcenter 通道
tdxcli -f json call get_version                 # exit 1 MCP不支持该tqcenter方法名
tdxcli -f json -C tqcenter call get_version     # 正常返回
```

## 已知行为

- **只发一次请求、不翻页。** http 通道批量接口每批 400 只（K 线每页几只随数据量变化：轻请求 100 只，
  300 只全量日线实测每页 3 只），响应里
  `has_more_stock_batch` 或 `has_more` 为 `true` 时只拿到第一页。实跑验证：`call get_market_snapshot_batch`
  传 401 只代码，`stock_total` 是 401、`Value` 只有 400 只、`has_more_stock_batch` 为 `true`、
  `next_stock_batch_index` 为 400，且没有 `merged_pages` 键。要剩余部分自己带上翻页参数重发：
  批量类传 `stock_batch_start_index`（取响应的 `next_stock_batch_index`），K线传 `stock_page_index`
  （取响应的 `next_stock_page_index`，是股票在列表里的下标，不是页号）；
  实测带 `stock_batch_start_index=400` 重发能取回第 401 只。**重发时 `stock_list` 必须还是那份全量列表**——
  服务端按下标切片，传「当批切片 + start_index」不报错，但 `Value` 是 `null`（exit 0，静默空结果）。
  `market kline`、`market snapshot` 等专用命令已自动合并分页，没有这个问题。
- **安全边界：会写客户端状态的方法（改自选股、写数据、下单类）先征得用户确认再调；
  交易类 `order_stock` / `cancel_order_stock` 一律不调用**——CLI 的 trade 域刻意只读，
  用户要求下单属超出工具边界的请求，明确告知而不是透传绕过。交易常量参考
  references/constants/trade-constants.md，账户只读查询用 `trade query`（references/commands/trade-query.md）。
- method 名格式不对 exit 2（`method 名不合法: '1bad'，应为 tdx 函数名，如 get_market_data`）；
  格式对但不存在的方法由网关裁决，http 通道报 exit 1 `tdx 返回协议错误 code=-32601: MCP不支持该tqcenter方法名`。
- `--params-json` 不是合法 JSON 或不是对象，都是 exit 2（实跑验证）。
- `-p` 条目没有 `=` 也是 exit 2：`--param 需要 k=v 格式: 'baditem'`。
- 值里有空格、引号、`|` 时记得套 shell 引号；`k=v` 只按第一个 `=` 切，值本身可以含 `=`。
