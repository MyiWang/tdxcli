# 约定：退出码、错误输出与故障速查

## 退出码

| 退出码 | 含义 | 典型原因 |
|---|---|---|
| 0 | 成功 | 结果为空也是 0，见下一节 |
| 1 | tdx 业务错误 | 账户未登录、HTTP 网关没开放该方法、客户端缺数据；分页数据没取完（见下） |
| 2 | 参数错误 | 选项或取值不合法、代码格式错、全局选项写到了子命令后面 |
| 3 | 连接失败 | 通达信客户端没启动或没登录；tqcenter 路径不对 |

错误信息统一打到 stderr，一行 `[错误 exit=N] 原因`，stdout 不输出任何内容。
脚本里先看退出码：exit 2 是自己传错了，改参数，不要原样重试。

## 三类错误长什么样

exit 2（参数）：

```
[错误 exit=2] period 不合法: '2d'，可选: 1m, 5m, 15m, 30m, 1h, 1d, 1w, 1mon, 1q, 1y
[错误 exit=2] 证券代码 格式不合法: 'value'，应为 代码.市场，如 688318.SH / 600000.SZ
```

exit 3（连接）：

```
[错误 exit=3] 无法连接 tdx HTTP 服务 http://127.0.0.1:17709/（请确认通达信客户端已启动）：[WinError 10061] 由于目标计算机积极拒绝，无法连接。
```

exit 1（业务）：

```
[错误 exit=1] tdx 返回协议错误 code=-32601: MCP不支持该tqcenter方法名
[错误 exit=1] tdx 返回协议错误 code=-32002: 底层RPC返回空数据
[错误 exit=1] stock_account 失败: 资金账户未登录或不存在。
[错误 exit=1] get_market_data 的分页数据没有取完，已放弃（不返回部分数据）：next_stock_page_index=1 没有越过当前下标 1，但服务端仍报告有更多数据。已合并 2 页、取回 1 只（请求 2 只）；可缩小股票列表或日期范围后重试
```

最后一种是分页合并的护栏：网关还有更多数据却翻不过去时，CLI 宁可报错也不输出部分数据。大列表遇到它，把股票列表切小或缩短日期区间后重试。

未知选项、缺必填参数这类用法错误由命令行框架自己报，同样是 exit 2，格式是错误框，如 `No such option: -f`。

## 退出码是 0 但结果为空

这些情况不报错，要自己检查数据：

| 现象 | 原因 |
|---|---|
| `market kline` 的 `KlineTotal` 里该代码是 0，数据块里只有 `ErrorId` 和空的 `Value: []` | 市场后缀写错（如 `600000.SZ`），或客户端没下载该品种的盘后数据 |
| `formula scan --kind xg` 只有分页元数据，没有任何证券键 | 没有证券命中，属正常 |
| `etf kzz` 的 `Value` 是 `[]` | 客户端没下载可转债数据包 |
| `sector members` 的 `Value` 是 `[]` | 板块代码没带后缀（`881355` 不行，要写 `881355.SH` 或直接写板块名） |
| `sector list` 返回的是股票代码 | http 网关把这个方法路由到了自选股；改用 `sector stocks --market 10` 或 `-C tqcenter` |
| `call` 批量接口续页时 `Value` 是 `null` | 重发时 `stock_list` 传成了当批切片。必须每次传与首次相同的全量列表，服务端按 `stock_batch_start_index` 下标切片 |

## 故障速查

| 症状 | 处置 |
|---|---|
| exit 3 | 通达信客户端未启动或未登录。进程在跑不等于行情服务起来了，登录后才会监听 17709 |
| exit 3，提示 tqcenter 通道未配置客户端路径 | `tdxcli config set tqcenter.path <客户端目录>/PYPlugins/user` |
| exit 1 `MCP不支持该tqcenter方法名` | http 网关没开放该方法，加 `-C tqcenter` |
| exit 1 `code=-32002 底层RPC返回空数据` | 入参指向的数据服务端没有：分类号无效（`sector stocks --market 99`）、指数后缀写错（`etf trackzs 000016.SZ`）、区间里没有交易日（`market trading-dates --start 20270201 --end 20270205`）。核对入参；它和「返回空」不同，服务端明确报了错 |
| `finance query` 退出码 0 但值是 `null` | 没传 `--fields`。五个 kind 都必须显式传字段码 |
| `market snapshot` 退出码 0 但 `Value` 里缺某只代码 | 那只代码取不到行情（无行情品种、后缀写错），顶层 `Error` 里列了失败原因；stderr 同时提示 `[警告] 请求 N 只，返回 M 只；未返回：…` |
| stderr 提示 `[警告] 请求 N 只，返回 M 只；未返回：…` | 结果里缺了请求清单中的证券，stdout 里的数据照常可用。`market kline` 多半是清单里有取不到行情的代码；先核对后缀和客户端数据 |
| stderr 提示 `[警告] front 复权后有 … 只股票出现 ≤0 的价格` | 减法复权把高分红股票的历史价格减穿了 0，之后的涨跌幅没有意义。算涨跌幅改用 `--dividend none`，见 references/constants/kline-params.md |
| exit 1 `资金账户未登录或不存在` | 在客户端里登录该资金账号后再 `trade query` |
| exit 1 `ErrorId=10` 且提到缺某个参数名 | http 网关要的参数名与 Python 版不同。财务族 CLI 已自动适配；其他方法用 `call` 换参数名试，或走 `-C tqcenter` |
| K 线返回 0 条 | 核对市场后缀（references/constants/market-suffix.md）；确认客户端下载了对应盘后数据 |
| 公式输出全是 null 或前段 null | 显式传 `--args`；必要时加大 `--warmup` |
| `No such option: -f` | 全局选项写到了子命令后面，挪到 `tdxcli` 之后 |
| `Argument list too long` | 命令行上的代码太多（上限约 32KB，约 3000 只），改用 `--codes-file` 或 stdin |
| 输出变成一段 JSON，stderr 提示「已降级为 JSON」 | 该形状不支持表格，属正常；要表格换 `-f csv` 试试，或直接用 json |
| 局域网或远程取数 | 17709 只绑定 127.0.0.1：在客户端机器做 portproxy 或 SSH 隧道，再 `tdxcli config set http.url http://<转发地址>:17709/` |
