# etf trackzs —— 跟踪某指数的全部 ETF

封装 `get_trackzs_etf_info`。传一个指数代码，返回市场上跟踪它的全部 ETF 及规模，用来回答
「这个指数有哪些 ETF 可买、哪只规模最大」。单只指数一次查询；带现价、昨收、净值（IOPV）、
份额与规模，挑规模时不需要再叠加快照。

## 语法

`tdxcli [全局选项] etf trackzs <指数代码>`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `zs_code` | 是 | — | 指数代码，必须带市场后缀，如 `000016.SH`（上证50）、`950162.CSI`（中证指数）；格式不合法 exit 2 |

## 输入

- 指数代码按 `代码.市场后缀` 写：沪市指数 `.SH`，中证 `.CSI`，国证 `.CNI`；后缀表见 references/constants/market-suffix.md。
- 不知道某 ETF 跟踪哪个指数时，反着查：`sector stocks --market 91`（ETF 追踪的指数，实测 118 个）拿到指数列表，再逐个用本命令看跟踪它的 ETF。
- 板块指数（`880xxx.SH`/`881xxx.SH`）不是 ETF 跟踪对象，别传给本命令。

## 输出

json：`{"ErrorId": "0", "Value": [...]}`，每只 ETF 一条记录，字段含义见 references/fields/trackzs-etf.md：

```json
{
  "ErrorId": "0",
  "Value": [
    {"Code": "510100.SH", "IOPV": "2.8557", "Name": "上证50ETF易方达",
     "NowPrice": "2.861", "PreClose": "2.879", "Sz": "26.20", "Zgb": "91580.68"},
    "…"
  ]
}
```

- 值全是字符串；`Sz` 单位亿元、`Zgb` 单位万份，比较规模用 `Sz`。
- table / csv：`Code, IOPV, Name, NowPrice, PreClose, Sz, Zgb` 一列一个字段，一行一只 ETF；`Name` 在窄终端会被截断，落盘（`-o`）用固定 300 列宽不截断。

## 示例

```bash
# 上证50 的全部 ETF，按规模挑
tdxcli -f json etf trackzs 000016.SH

# 中证指数公司的指数
tdxcli -f json etf trackzs 950162.CSI

# 给人看的表
tdxcli etf trackzs 000016.SH

# 只要代码和规模，接管道处理
tdxcli -f json etf trackzs 000016.SH | python -c "import sys,json; [print(r['Code'], r['Sz']) for r in json.load(sys.stdin)['Value']]"
```

## 已知行为

- 指数代码市场写错**不是返回空**，而是 exit 1：`000016.SZ`（该指数在沪市）报 `tdx 返回协议错误 code=-32002: 底层RPC返回空数据`。与「后缀写错返空」的惯例不同，看到 -32002 先核对指数的后缀。
- `Name` 里可能出现重复或带空格的简称（官方样本即如此），识别 ETF 以 `Code` 为准。
