# sector members —— 板块成份股

封装 `get_stock_list_in_sector`。传入板块指数代码、板块名称或客户端自定义板块简称，返回成份股列表。
最该知道的一件事：**板块代码必须带市场后缀**（`881355.SH`），不带后缀的 `881355` 返回空列表不报错；
另外入参是「不支持的代码」时会**默认返回自选股列表**，空结果和「结果像自选股」都要先怀疑入参。

## 语法

`tdxcli [全局选项] sector members <板块代码或名称> [--block-type 0|1] [--list-type 0|1]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `block_code` | 是 | — | 板块指数代码（`881355.SH`）、板块名称（`钛金属`）；`--block-type 1` 时是自定义板块简称（`ZXG` 自选股、`TJG` 临时条件股） |
| `--block-type` | 否 | `0` | `0` 传板块指数代码或名称（默认）；`1` 传客户端里预先定义好的自定义板块简称 |
| `--list-type` | 否 | `1` | `0` 仅代码 / `1` 代码+名称 |

## 输入

- 板块指数代码从 `sector stocks --market 10` 或 `sector list`（见 references/commands/sector-list.md 的通道怪癖）拿；名称只支持 A 股板块，直接写中文（如 `钛金属`）即可。
- 代码形态见 references/constants/sector-classification.md（`880`/`881` 板块、指数板块的 domain 对照）。
- 空字符串 exit 2；不支持「全部A股」「沪深A股」这类系统分类（官方注明），要整个市场的代码用 `sector stocks`。

## 输出

json：`{"ErrorId": "0", "Value": [...]}`。`--list-type 0` 是字符串列表
`["000158.SZ", "000409.SZ", …]`；`--list-type 1` 是字典列表：

```json
{
  "ErrorId": "0",
  "Value": [
    {"Code": "000158.SZ", "Name": "常山北明"},
    {"Code": "000409.SZ", "Name": "云鼎科技"},
    "…"
  ]
}
```

table / csv：`--list-type 0` 单列 `value`；`--list-type 1` 是 `Code, Name` 两列，落盘 CSV 首行是表头。
结果较大（如 232 只）也一次返回，无需分页处理。

## 示例

```bash
# 研究行业板块成份股（代码必须带后缀）
tdxcli -f json sector members 881355.SH --list-type 1

# 直接传板块名称更省事
tdxcli -f json sector members 钛金属 --list-type 1

# 自选股列表（客户端自定义板块简称 ZXG）
tdxcli -f json sector members ZXG --block-type 1

# 仅代码，喂给其他命令
tdxcli -f csv sector members 881355.SH --list-type 0 | tail -n +2 | tdxcli -f json market snapshot --codes-file -
```

## 已知行为

- 代码不带后缀返回空列表、exit 0：`sector members 881355` → `Value: []`；写全 `881355.SH` 才有 232 只。
- 传客户端不支持的板块代码（如 `880001.SH`）**不报错，默认返回自选股列表**（官方文档注明）。核对：返回的是不是你自选股里的股票。
- 板块名称仅支持 A 股板块；扩展板块指数（如 `US0499.UZ` 美股板块）按官方文档可用代码传入，名称不行。
- 结果像自选股又有两种可能：入参是自定义板块简称但忘了 `--block-type 1`，或板块代码不被支持。先修入参再怀疑数据。
