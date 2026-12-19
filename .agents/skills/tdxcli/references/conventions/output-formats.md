# 约定：输出格式、字段过滤与落盘

## 三种格式的分工

| `--format` | 用途 | 特点 |
|---|---|---|
| `json` | 程序和 Agent 消费 | 服务端原始数据无损输出；`--fields` 对它不起作用，永远是全字段 |
| `csv` | 给 Excel、pandas | 首行是列名；`utf-8-sig` 编码，Excel 直开不乱码；空值是空单元格 |
| `table` | 给人看 | rich 表格，带标题；窄终端会折行、截断列名 |

Agent 读数据一律用 json。table 和 csv 是按形状重新排列过的展示视图：会丢掉包装键、受 `--fields` 过滤，table 还会把列表单元格压成 `a|b|c`。

stdout 只有数据；提示、警告、错误都在 stderr。两个通道都遵守这条（tqcenter 自己的日志已被改道到 stderr），所以 `-f json` 的输出可以直接管道给 `json.load`。

## `--fields`：只过滤 table 和 csv

- 写法：逗号分隔的服务端原字段名，大小写敏感，如 `--fields Date,Close,Volume`。可用字段名查各命令对应的 `fields/` 字典。
- 写了数据里不存在的字段会被忽略；如果全都不存在，按全部字段输出，不报错。
- 列的顺序跟 `--fields` 的书写顺序一致；不写时按服务端返回顺序（http 通道实测是字母序）。
- json 不受影响。要少量字段又要 json，就取全量后自己挑。

## `-o` 落盘

- 格式跟 `--format`（默认 table），与文件扩展名无关：`-f json -o x.csv` 写出来的是 JSON。
- 落盘时 stdout 什么都不输出；表格按固定 300 列宽渲染，不随终端宽度截断。
- csv 用 `utf-8-sig`，json 和 table 用 `utf-8`。相对路径按当前目录解析。

```bash
tdxcli -f csv -o kline.csv market kline 688318.SH --count 20
tdxcli -f json -o kline.json market kline 688318.SH --count 20
```

## table 和 csv 的列由返回数据的形状决定

tdxcli 按返回数据的形状自动选表格布局，所以同一条命令在不同情况下列会不同。各命令的实测样式写在它自己的 `commands/` 文件里，下面是通用规则：

| 返回数据的形状 | 表格布局 | 哪些命令会命中 |
|---|---|---|
| 每只证券一组等长数组 | 长表：`code, idx` + 字段，一行一个数据点 | `market kline`、`formula scan`、`formula run-src` |
| 每只证券一个字段字典 | 1–2 只：转置成 `field` + 证券代码做列；3 只及以上：`code` + 字段，一行一只 | `market snapshot`、`call get_stock_info_batch`、`call get_more_info_batch` |
| 扁平字段字典 | 两列 `key, value` | `market stock-info`、`market more-info` |
| 列式字典（字段 → 数组） | 一列一个字段 | `market trading-dates`（http 通道）、`formula indicator` |
| 字典列表 | 长表，表头是所有键的并集 | `formula list`、`sector stocks --list-type 1`、`sector members`、`etf trackzs` |
| 标量列表 | 一列 `value` | `sector stocks --list-type 0`、`sector list`、`market trading-dates`（tqcenter 通道） |
| pandas DataFrame（tqcenter 通道 K 线） | `code, idx, Date` + 字段 | `market kline -C tqcenter` |

固定规则：

- `ErrorId` 和分页元数据键（`has_more*`、`stock_*`、`StockBatchPaged`、`merged_pages` 等）在 table/csv 里隐去，json 里保留。
- 空值在 table/csv 里是空白，json 里是 `null`。
- 逐股记录表里的列表单元格用 `|` 连接，超过 8 个元素截断成 `a|b|…(+n)`；csv 不截断。

**认不出的形状会降级为 JSON**，并在 stderr 提示 `[tdxcli] 该数据形状不支持表格展示，已降级为 JSON 输出`。
实测会降级的是 `formula info`（参数表是嵌套结构）和 `formula scan --kind xg` 没有命中时（只剩分页元数据）。
看到这个提示不是出错：数据在 stdout 里是完整的，只是没有排成表。

## json 里的分页元数据

大列表会被自动分页合并（http 通道：K 线每页几只随数据量变化、轻请求 100 只，快照和批量公式每批 400 只），合并痕迹留在 json 顶层，读数据时跳过即可：

| 键 | 含义 |
|---|---|
| `stock_total` | 请求列表的长度（列表里有重复代码时比结果的证券键数大） |
| `merged_pages` | 实际合并了几页，只在发生过合并时出现 |
| `has_more` / `has_more_stock_batch` | 恒为 `false`：全部页取完才输出，取不完时命令 exit 1，不返回部分数据 |
| `KlineTotal` | `market kline` 每只证券返回的 K 线条数，`{代码: 条数}`，跨页合并后覆盖全部返回的证券；为 0 说明这只证券没取到数据 |
| `stock_page_count` `stock_page_size` `stock_page_index` | 只描述第一页，不要拿来判断完整性 |

合并要么完整要么报错，不需要自己数页。请求清单里有证券整个没出现在结果里时，stderr 会提示 `[警告] 请求 N 只，返回 M 只；未返回：…`（退出码仍是 0）。
