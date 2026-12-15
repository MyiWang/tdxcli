# sector stocks —— 系统分类成份股（全市场代码列表的来源）

封装 `get_stock_list`。按分类号返回一类证券的代码列表；`--market 5`（所有 A 股，实测 5585 只）一次
1–3 秒返回全部，是「全市场代码列表」的标准来源，落盘后喂给 `--codes-file` 反复使用（管线见
references/conventions/codes-input.md）。分类号全集见 references/constants/sector-classification.md。

## 语法

`tdxcli [全局选项] sector stocks [--market 分类号] [--list-type 0|1]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `-m` / `--market` | 否 | `5` | 分类号，纯数字；`5` 所有 A 股、`23` 沪深300、`27` 中证2000、`10` 所有板块指数等，全集见 references/constants/sector-classification.md |
| `--list-type` | 否 | `1` | `0` 仅代码 / `1` 代码+名称；返回形状不同，见输出 |

## 输入

- `--market` 必须是纯数字（`23` 可以，`hs300` 不行，exit 2）；分类号无效（如 `99`）报 exit 1 `底层RPC返回空数据`，对照分类号表检查。
- 官方文档还列出了基金/期货/港股等分类（30~36、101~113 等），取什么由客户端装了什么数据决定。

## 输出

json：`{"ErrorId": "0", "Value": [...]}`，元素形状随 `--list-type`：

- `--list-type 0`：字符串列表（`--market 10` 时是板块指数代码）：

```json
{"ErrorId": "0", "Value": ["000001.SZ", "000002.SZ", "000006.SZ", "…共 5585 个"]}
```

- `--list-type 1`：字典列表：

```json
{"ErrorId": "0", "Value": [{"Code": "000001.SZ", "Name": "平安银行"},
 {"Code": "000063.SZ", "Name": "中兴通讯"}, "…"]}
```

table / csv：`--list-type 0` 是单列 `value`；`--list-type 1` 是 `Code, Name` 两列。落盘 CSV 的首行是表头，
喂给 `--codes-file` 前要去掉（用 `tail -n +2` 或 PowerShell `Select-Object -Skip 1`）。

## 示例

```bash
# 沪深300 成份股 → 批量快照，一条管道完成
tdxcli -f csv sector stocks --market 23 --list-type 0 | tail -n +2 | tdxcli -f json market snapshot --codes-file -

# 全部 A 股（约 5500 只）落盘，反复使用
tdxcli -f csv -o all_codes.csv sector stocks --market 5 --list-type 0
tail -n +2 all_codes.csv | tdxcli -f json formula scan UPN --codes-file - --kind xg --args 3 --count 10

# 所有板块指数代码（587 个；与 sector list 的关系见 references/commands/sector-list.md）
tdxcli -f json sector stocks --market 10 --list-type 0

# 中证2000 成份股，带名称
tdxcli -f json sector stocks --market 27
```

## 已知行为

- CLI 的 `--list-type` 默认是 `1`（官方函数签名默认 0），不带参数拿到的是代码+名称。
- 分类号无效是 exit 1 而不是空列表（`code=-32002 底层RPC返回空数据`），和「后缀写错返空」的惯例不同。
- 5585 只全量也在一次响应里返回，没有触发分页合并；耗时分秒级，放心直接取全量。
- `--list-type 0` 的结果只保证是代码，含义由分类号决定：`--market 10` 返回的是板块指数代码而不是个股，后续喂给只吃个股的命令（如 `finance query`）会得到空数据。
