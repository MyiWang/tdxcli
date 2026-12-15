# market trading-dates —— 交易日列表

封装 `get_trading_dates`。返回 A 股交易日的 `YYYYMMDD` 字符串列表，升序。判断「某天是否开盘」、
「最近 N 个交易日是哪几天」用这一条命令，不要拉 K 线自己数日期。

## 语法

`tdxcli [全局选项] market trading-dates [-m 市场] [--start YYYYMMDD] [--end YYYYMMDD] [-c N]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `-m` / `--market` | 否 | `SH` | 市场代码；官方文档注明该方法暂固定为 SH |
| `--start` | 否 | 空 | 起始日期 YYYYMMDD；空 = 不限 |
| `--end` | 否 | 空 | 结束日期 YYYYMMDD；空 = 今天 |
| `-c` / `--count` | 否 | `-1` | 返回最近的 count 个交易日；`-1` = 不限制 |

## 输入

- 依赖客户端已下载上证指数（999999）的日线数据（官方注明）。
- 什么都不传：返回本地数据里的全部交易日（实测从 19901219 起 8785 个），一次返回、无分页。
- 只给 `--start`：从起始日取到今天；`--start`、`--end` 都给则取区间内（含端点）的交易日。
- `--count N`：在限定区间内取离 `--end`（默认今天）最近的 N 个交易日。如 `--end 20261210 --count 3` 返回 20261208–20261210。
- `--market` 官方注明暂固定 SH。实测传 `SZ` 不报错，返回同一份日历（沪深交易日历本来就一致）。

## 输出

json，两个通道形状不同，解析前先看通道（见 references/conventions/channels.md）。

http 通道（默认）：

```json
{
  "Date": ["20261209", "20261210", "20261211", "20261214", "20261215"],
  "ErrorId": "0"
}
```

tqcenter 通道（`-C tqcenter`）是纯列表，没有包装：

```json
["20261209", "20261210", "20261211", "20261214", "20261215"]
```

- 日期升序，`--count N` 取到的最近 N 个也按升序排，最新一天在末尾。
- table / csv：单列。http 形状下列名 `Date`，tqcenter 形状下是 `value`。

## 示例

```bash
# 最近 5 个交易日，给程序读
tdxcli -f json market trading-dates --count 5

# 判断某个日期是否交易日：交易日返回含它的列表，否则 exit 1
tdxcli -f json market trading-dates --start 20261212 --end 20261212

# 取 2026 年 1 月的交易日
tdxcli -f json market trading-dates --start 20260101 --end 20260131

# 最近 60 个交易日，落盘 CSV
tdxcli -f csv -o days.csv market trading-dates --count 60
```

## 已知行为

- 区间里一个交易日都取不到（周末 / 节假日 / 未来日期 / 早于本地数据 / `--start` 晚于 `--end`）时，
  http 通道报 exit 1 `tdx 返回协议错误 code=-32002: 底层RPC返回空数据`，而不是返回空列表；
  tqcenter 通道同样情况返回 `[]`、exit 0。「没有交易日」在 http 通道是业务错误，脚本要按退出码分支处理。
- `Date` 里的值是字符串，比较、加减天数前自己转 `datetime`。
- 交易日历只覆盖 A 股（官方注明目前仅支持 A 股），没有港股、美股日历。
