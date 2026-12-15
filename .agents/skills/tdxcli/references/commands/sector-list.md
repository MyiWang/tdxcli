# sector list —— A 股板块代码列表（http 通道有路由怪癖，先看这里）

封装 `get_sector_list`（`--ds` 时 `get_sector_list_ds`），按官方定义应返回全部板块指数代码（`880081.SH`…，
实测 587 个）。**http 通道把这个方法路由到了自选股**：`sector list` 默认返回的是自选股里的股票代码，
不是板块代码。要板块代码，两个可靠写法：`sector stocks --market 10`（同一份数据，默认通道即可），
或 `-C tqcenter sector list`。

## 语法

`tdxcli [全局选项] sector list [--ds] [--list-type 0|1]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `--ds` | 否 | 关 | 改调 `get_sector_list_ds`（扩展市场板块，官方样本形如 `HK0201.UZ`） |
| `--list-type` | 否 | `0` | `0` 仅代码 / `1` 代码+名称 |

## 输入

无位置参数。板块代码的用途见 references/commands/sector-members.md（成份股）与 references/commands/finance-query.md（bkjy）。

## 输出

`--list-type 0` 是字符串列表，`--list-type 1` 是字典列表。正确路由时（tqcenter 通道实测）：

```json
["880081.SH", "880082.SH", "880201.SH", "…共 587 个"]
```

```json
[{"Code": "880081.SH", "Name": "轮动趋势"},
 {"Code": "880082.SH", "Name": "板块趋势"},
 "…"]
```

http 通道带 `ErrorId` 包装（`{"ErrorId": "0", "Value": [...]}`），tqcenter 通道直接是列表；
被路由到自选股时（见已知行为）列表元素是个股代码。

table / csv：`--list-type 0` 单列 `value`；`--list-type 1` 是 `Code, Name` 两列。

## 示例

```bash
# 推荐：默认通道拿全部板块指数代码（587 个）
tdxcli -f json sector stocks --market 10 --list-type 0

# tqcenter 通道的 sector list，得到同样的板块代码列表
tdxcli -C tqcenter -f json sector list

# 板块代码 + 名称
tdxcli -C tqcenter -f json sector list --list-type 1
```

## 已知行为

- **http 通道 `sector list` 返回自选股股票代码**（本机实测 12 只个股，如 `600233.SH`），不是板块代码，也不报错。判断是否踩中：返回元素是 `000xxx.SZ` 这类个股代码而不是 `880xxx.SH`。
- `sector stocks --market 10` 与 `get_sector_list` 是同一份数据（官方文档注明二者等价），默认通道实测都返回 587 个板块代码，优先用它。
- `--ds`（扩展市场板块）两个通道实测都返回空列表、exit 0——本机客户端没下载扩展市场数据。官方样本是 `HK0201.UZ` 港股板块；需要时先在客户端下载扩展行情后再试。
- `--list-type 1` 在 http 通道的自选股结果上同样生效（返回 `[{Code, Name}, …]` 的自选股），别把名称列误当板块名。
