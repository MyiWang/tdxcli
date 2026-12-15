---
name: tdxcli
description: 通过 tdxcli 命令行工具获取通达信 TdxQuant 量化数据。凡用户提到 A股行情、K线、快照、技术指标（MACD/KDJ等）、公式计算、选股扫描、财务数据、板块/成份股、ETF/可转债、资金账户持仓查询，或提到通达信/TDX/TdxQuant/tqcenter——即使用户没说"tdxcli"——只要本机装有 tdxcli 且通达信客户端在运行，就用本技能正确取数，不要自己摸索参数。
---

# tdxcli —— 通达信 TdxQuant 数据 CLI 使用指南

tdxcli 封装了通达信 TdxQuant（tqcenter）的约 80 个数据能力，MVC 分层、HTTP/tqcenter 双通道。
安装位置：`pip install -e C:\share\tdx_quant`（已装则 `tdxcli --help` 可用；也可 `python -m tdxcli`）。

## 铁律（先读这个，都是踩过的坑）

1. **全局选项必须写在子命令之前**：`tdxcli -f json market kline ...` ✅；
   `tdxcli market kline -f json ...` ❌（click 约定，报 "No such option"）。全局选项：
   `-C/--channel http|tqcenter`、`--url`、`--timeout`、`-f/--format table|json|csv`、`-o/--output 文件`。
2. **证券代码必须带市场后缀**：`688318.SH`、`000001.SZ`。写错后缀**不会报错**，只会返回 0 条数据
   （例：600000 是上交所，写 600000.SZ 得到空结果）。
3. **退出码即诊断**：0 成功；1 tdx 业务错误（stderr 有 ErrorId 与原因）；2 参数格式错；
   3 连不上（先确认通达信客户端已启动——HTTP 通道 `netstat -ano | findstr 17709` 可验证）。
4. **超过 ~50 只代码用 `--codes-file`**：Windows 命令行上限 32KB。传文件路径或 `-`（stdin），
   每行一个代码，支持 `#` 注释与逗号/空格分隔。`formula scan` 超 500 只自动分批，无需手工拆。
5. **JSON 是无损数据，table/csv 是展示**：`--fields` 过滤只作用于 table/csv，JSON 永远返回全字段。
   Agent 消费数据一律用 `--format json`；给人看/给 Excel 用 table/csv。
6. **预热自动，不要手动拼 count**：`formula indicator/scan` 的 count 默认走预热引擎
   （默认 250 根、不低于公式最大参数×2）。输出出现 null 线时，先检查是否显式传了 `--args`——
   公式参数为空时部分公式线可能为 null（服务端行为），显式 `--args 5,10,20,60` 可解。
7. **选命令前先查 references/data-capability.md**：52周高低/估值/市值/连板统计/解禁日期等
   都有直接命令（多为 `market more-info`），能取数就不要拉 K 线自算。
8. **trade 域只读**：CLI 不封装下单/撤单。需要下单是超出本工具边界的请求，明确告知用户。
9. **数据可得性依赖客户端**：盘后数据下载决定 K线范围；可转债/财务数据需客户端下载数据包。

## 命令地图

| 命令 | 用途 | 关键参数 |
|---|---|---|
| `market kline <codes>...` | 历史 K 线（自动分页聚合） | `--period 1d` `--count -1` `--dividend front` `--fields` `--codes-file` |
| `market snapshot <codes>...` | 实时快照批量 | `--fields` `--codes-file` |
| `market trading-dates` | 交易日列表 | `--count N` |
| `market stock-info <code>` | 证券基本信息：名称/股本/上市日期/行业（单只） | `--fields` |
| `market more-info <code>` | 证券更多信息：**52周高低**/估值PE·PB/市值/多周期涨幅/涨跌停/连板/解禁等重要日期（130+字段） | `--fields` |
| `formula indicator <NAME> <code>` | 单票指标（自动预热两步编排） | `--args "12,26,9"` `--kind zb/xg/exp` `--warmup` |
| `formula scan <NAME> <codes>...` | 批量公式（>500 自动分批） | 同上 + `--codes-file` `--return-count` `--return-date` |
| `formula run-src '<src>'` | 临时公式源码批量计算 | `--kind` `--codes-file` |
| `formula list` / `formula info <CODE>` | 公式列表 / 参数表（预热决策依据） | `--kind` |
| `finance query <kind> <codes>...` | 财务/交易数据 | kind: financial/gp-one/gpjy/bkjy/scjy |
| `sector stocks` / `sector list` / `sector members <block>` | 分类成份股 / 板块列表 / 板块成份股 | `--market 5/23/27...` |
| `etf trackzs <zs_code>` / `etf kzz <code>` | 跟踪指数 ETF / 可转债 | — |
| `trade query <asset/orders/positions/history> -a <账号>` | 账户只读查询 | `--account-type` `--code` `--cancelable-only` |
| `call <method> [-p k=v] [--params-json -]` | 透传任意 tq.* 函数（兜底一切） | 未封装能力用它，签名见仓库 docs/ |

## 参考字典（按需读取，别背）

以下查询型知识放 references/，按需读对应的一份，不要全量加载：

**`references/data-capability.md`（选路径的入口，优先读）** — 数据能力索引：
用户要的数据 → 命令与字段的映射（52周高低/估值/市值/涨跌停/连板/重要日期等高频需求），
以及哪些数据没有直接命令只能自算。**决定用哪个命令前先读它，避免绕路自算**。

**finance 字段码字典 `references/finance/<kind>.md`**（码→中文说明），
用户要的数据类型与文件的映射：

| 用户要的数据（举例） | 读哪份 | 规模 |
|---|---|---|
| 每股收益 / 净资产 / 利润表 / 资产负债表 / 现金流 | `finance/financial.md` | FN 478 |
| 股东人数 / 龙虎榜 / 融资融券明细 / 大宗交易 / 陆股通持股 | `finance/gpjy.md` | GP 52 |
| 发行价 / 业绩预告（个股单项） | `finance/gp-one.md` | GO 48 |
| 板块市盈率 / 市净率 / 总市值 | `finance/bkjy.md` | BK 15 |
| 全市场融资余额 / 涨停家数 / 北向资金（需 tqcenter 通道） | `finance/scjy.md` | SC 42 |

返回结果里的字段码需要向用户解释时，也按域读对应文件。

**常量枚举 `references/constants/<场景>.md`**（按场景读对应一份）：

| 场景 | 读哪份 | 内容 |
|---|---|---|
| 不确定代码后缀 / 后缀写错返空排查 | `constants/market-suffix.md` | 30 个后缀 + 常见错误（600xxx 属 SH） |
| 取K线/算指标，要确认周期或复权口径 | `constants/kline-params.md` | period 枚举、dividend str↔int 映射、ForwardFactor 注意 |
| 板块 / 成份股 / 分类查询 | `constants/sector-classification.md` | sector 分类号（中证2000→27）、板块 domain |
| 透传交易类函数（罕见） | `constants/trade-constants.md` | order_type / price_type / account_type |

## 典型配方

**取最近 N 日收盘价（程序消费 → JSON；Excel → CSV）：**
```bash
tdxcli --format json market kline 688318.SH --count 20 --fields Date,Close
tdxcli --format csv -o kline.csv market kline 688318.SH --count 20 --fields Date,Open,High,Low,Close
```

**大列表（全市场/自选股文件，PowerShell 管道）：**
```powershell
Get-Content codes.txt | tdxcli market kline --codes-file - --count 5 -f json
```

**指标计算（MACD 双线，预热自动）：**
```bash
tdxcli -f json formula indicator MACD 688318.SH --args 12,26,9
```

**批量选股扫描（xg 只返回命中的股票，空结果=无人命中属正常）：**
```bash
tdxcli -f json formula scan UPN --codes-file all_codes.txt --args 3 --kind xg --count 10
```

**沪深300 成份股 → 落盘：**
```bash
tdxcli -f csv -o hs300.csv sector stocks --market 23
```

**公式参数表（判断预热/参数合法性）：**
```bash
tdxcli formula info MACD        # 返回 Para 的 Min/Max/Default
```

## 故障速查

| 症状 | 原因与处置 |
|---|---|
| exit 3 连接失败 | 通达信客户端未启动；或 tqcenter 通道 `config set tqcenter.path C:\share\tdx_test\PYPlugins\user` |
| exit 1 ErrorId=9 账户未登录 | 客户端里登录该资金账号后再 `trade query` |
| exit 1 "MCP不支持该tqcenter方法名" | HTTP 网关白名单缺该方法 → `-C tqcenter` 切 Python 通道 |
| exit 1 ErrorId=10 (scjy) | scjy 的 HTTP 网关适配有误 → 必须用 tqcenter 通道 |
| K线返回 0 条 | 检查市场后缀是否写错；或客户端未下载对应盘后数据 |
| 公式输出 null | 显式传 `--args`；必要时加大 `--warmup` |
| 命令行 "No such option: --format" | 全局选项写到了子命令后面，挪到 `tdxcli` 之后、子命令之前 |
| 局域网/远程取数 | 17709 仅绑 127.0.0.1：客户端机器做 portproxy/SSH 隧道后 `config set http.url http://<转发地址>:17709/` |

## 通道说明

默认 HTTP（`http://127.0.0.1:17709/`，需客户端运行）；`-C tqcenter` 切 Python import 通道
（能力最全，首次使用需 `tdxcli config set tqcenter.path <客户端目录>/PYPlugins/user`）。
两通道数据一致；拿不准哪个方法走哪条通道时，先用 tqcenter 试，它覆盖最全。
