---
name: tdxcli
description: 通过 tdxcli 命令行工具获取通达信 TdxQuant 量化数据。凡用户提到 A股行情、K线、快照、技术指标（MACD/KDJ等）、公式计算、选股扫描、财务数据、板块/成份股、ETF/可转债、资金账户持仓查询，或提到通达信/TDX/TdxQuant/tqcenter——即使用户没说"tdxcli"——只要本机装有 tdxcli 且通达信客户端在运行，就用本技能正确取数，不要自己摸索参数。
---

# tdxcli —— 通达信 TdxQuant 数据 CLI

`tdxcli` 封装了通达信 TdxQuant（tqcenter）的数据能力：行情、公式、财务、板块、ETF/可转债、账户只读查询，外加 `call` 兜底透传全部 tq.* 方法。
本文件是能力总表。执行任何命令前，先读它对应的那份参考——里面有完整参数表、输入格式、真实输出样例和坑。
不要靠 `--help` 试错，更不要拉 K 线自己算一遍工具已经给好的数。

安装自检：`tdxcli --help` 可用即可（`pip install -e C:\share\tdx_quant`，也可 `python -m tdxcli`）。连接失败（exit 3）先确认通达信客户端已登录。

## 三步选取

1. **要什么数据 → 有没有直接命令**：读 references/data-capability.md（需求 → 命令与字段）。52 周高低、估值、市值、多周期涨幅、连板统计、解禁日期这些都是现成字段，不需要自己算。
2. **命令怎么用 → 读它的参考**：`references/commands/<组>-<命令>.md`，文件名就是命令名把空格换成连字符（`market kline` → market-kline.md）。先读再执行，参数和输出格式都在里面。
3. **细节按需再查**：选字段读 `references/fields/`（行情、ETF、交易的返回字段）或 `references/finance/`（财务字段码）；定取值读 `references/constants/`；没有专用命令的能力读 `references/call/`。

## 能力总表

| 命令 | 拿到什么 | 详情 |
|---|---|---|
| `market kline <codes>…` | 历史 K 线：周期 `1m` 到 `1y`，五种复权，多只自动分页取完 | references/commands/market-kline.md |
| `market snapshot <codes>…` | 实时快照：现价、开高低、成交量额、五档盘口、内外盘；全市场一次取完 | references/commands/market-snapshot.md |
| `market trading-dates` | 交易日列表 | references/commands/market-trading-dates.md |
| `market stock-info <code>` | 证券基本信息：名称、股本结构、上市日期、行业与板块归属（62 个字段） | references/commands/market-stock-info.md |
| `market more-info <code>` | 证券更多信息：52 周高低、PE/PB/股息率、市值、多周期涨幅、涨跌停价、连板统计、解禁等日期（90 多个字段） | references/commands/market-more-info.md |
| `formula indicator <NAME> <code>` | 单只证券的技术指标 / 选股 / 专家系统公式，自动预热（MACD、KDJ、RSI…） | references/commands/formula-indicator.md |
| `formula scan <NAME> <stocks>…` | 批量跑公式，超过 500 只自动分批；`--kind xg` 是选股扫描 | references/commands/formula-scan.md |
| `formula run-src '<src>' <stocks>…` | 临时公式源码批量计算，不必先建公式 | references/commands/formula-run-src.md |
| `formula list` / `formula info <CODE>` | 有哪些公式可用 / 某公式的参数表和输出线名 | references/commands/formula-list.md、references/commands/formula-info.md |
| `finance query <kind> <codes>…` | 专业财务（FN）、个股单项（GO）、股票交易数据（GP）、板块交易数据（BK）、市场交易数据（SC） | references/commands/finance-query.md |
| `sector stocks` | 某分类的全部证券代码：所有 A 股、沪深300、中证2000…；也是全市场代码列表的来源 | references/commands/sector-stocks.md |
| `sector list` / `sector members <板块>` | 板块代码列表 / 某板块的成份股 | references/commands/sector-list.md、references/commands/sector-members.md |
| `etf trackzs <指数代码>` | 跟踪某指数的全部 ETF，含现价、IOPV、规模 | references/commands/etf-trackzs.md |
| `etf kzz <代码>` | 可转债的转股条款、评级、溢价率、转股价值 | references/commands/etf-kzz.md |
| `trade query <kind> -a <账号>` | 资金账户只读查询：资产、委托、持仓、历史成交 | references/commands/trade-query.md |
| `config show` / `config get` / `config set` | 查看与设置通道、地址、超时、tqcenter 路径 | references/commands/config-show.md、references/commands/config-get.md、references/commands/config-set.md |
| `call <method> [-p k=v]` | 透传任意 tq.* 方法：分红送配、新股申购、股本变动、涨跌停数据、批量版基本信息等 | references/commands/call.md |

## 透传能力（call）

没有专用命令的数据走 `call`。按域查目录，里面有每个方法的用途、参数、返回形状、http 通道是否可用、有无副作用：

| 域 | 里面有什么 | 目录 |
|---|---|---|
| 通用 | 版本、刷新缓存、检索证券、订阅行情、发消息或文件到客户端 | references/call/general.md |
| 行情 | 分红送配、新股申购、每日股本、批量价量、日线资金统计、涨跌停数据、批量基本信息 | references/call/market.md |
| 财务 | 按指定日期取数的 by_date 变体 | references/call/finance.md |
| 板块与自选股 | 自定义板块读写、股票标记 | references/call/sector.md |
| ETF/可转债 | 批量可转债信息 | references/call/etf.md |
| 公式 | 按文件跑公式、读写公式、喂数据等底层接口 | references/call/formula.md |
| 交易 | 账户句柄与查询；下单、撤单不调用 | references/call/trade.md |

## 铁律（都是踩过的坑）

1. **全局选项写在子命令之前**：`tdxcli -f json market kline …`。写到后面报 `No such option: -f`。五个全局选项见 references/conventions/global-options.md。
2. **证券代码必须带市场后缀**：`688318.SH`、`000001.SZ`。后缀写错不报错，只返回空。代码写法、`--codes-file`、全市场代码列表怎么来，见 references/conventions/codes-input.md。
3. **读数据用 json**：`-f json` 是无损输出；`--fields` 只过滤 table/csv。table/csv 的列随数据形状变化，规则见 references/conventions/output-formats.md。
4. **退出码即诊断**：0 成功；1 tdx 业务错误；2 参数错误（改参数，别原样重试）；3 连不上（先确认客户端已登录）。故障速查见 references/conventions/errors.md。
5. **两个通道**：默认 http；遇到 `MCP不支持该tqcenter方法名` 或网关怪癖就加 `-C tqcenter`。两个通道的 json 形状不同，见 references/conventions/channels.md。
6. **公式预热是自动的**：`formula indicator` 和 `formula scan` 的 count 默认走预热引擎，不要自己拼。输出里有 null 线时显式传 `--args`。
7. **trade 域只读**：CLI 不封装下单撤单，也不要用 `call` 调它们。用户要下单，明确告知超出工具边界。
8. **数据可得性取决于客户端**：盘后数据下载决定 K 线范围；可转债和专业财务要客户端下载数据包。退出码是 0 但结果为空的几种情况，见 references/conventions/errors.md。
9. **复权价不能直接算涨跌幅**：`--dividend front` / `back` 是减法、加法复权，日涨跌幅会失真，前复权还会出现负价；`front_ratio` / `back_ratio` 目前与它们相同。算收益率、波动率、回测用 `--dividend none`，等比前复权价 = 不复权价 × `ForwardFactor`。见 references/constants/kline-params.md。
10. **exit 0 的批量结果是取全的**：多只证券的命令会取完所有分页再输出，取不完直接 exit 1；请求清单里有证券没返回时 stderr 会提示 `[警告] … 未返回：…`。看到这条提示就先核对后缀，不要把缺了证券的结果当成全量。

## 参考文件地图

| 什么时候读 | 文件 |
|---|---|
| 不确定有没有直接命令 | references/data-capability.md |
| 执行某条命令之前 | `references/commands/` 下 21 份，每条命令一份 |
| 选字段、解释返回字段 | `references/fields/`（行情、ETF、交易）、`references/finance/`（财务字段码） |
| 周期、复权、后缀、分类号、配置键的取值 | `references/constants/` |
| 全局选项、代码列表、输出格式、报错、通道 | `references/conventions/` |
| 没有专用命令的能力 | `references/call/` 按域 7 份；用法见 references/commands/call.md |
