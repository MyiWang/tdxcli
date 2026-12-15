# market more-info —— 证券更多信息（52 周高低、估值、市值、连板、重要日期）

封装 `get_more_info`。一次返回 90 多个**服务端已经算好**的统计字段，不要拉 K 线自己算：
52 周最高最低、PE / PB / 股息率 / 贝塔、总市值和流通市值、5 日到 1 年的多周期涨幅、涨停价跌停价、连板统计，
以及解禁、回购、龙虎榜、业绩预告等最近日期。单只查询；多只要用 `call get_more_info_batch`（见 references/call/market.md）。

它和 `market stock-info` 是互补的两个字段集，不是包含关系：股本结构、上市日期、行业归属在 stock-info，估值和行情统计在这里。
哪个需求该用哪个字段，先查 references/data-capability.md。

## 语法

`tdxcli [全局选项] market more-info <code> [--fields 字段,…]`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `code` | 是 | — | 证券代码，单只，如 `688318.SH` |
| `--fields` | 否 | 全部 | 字段筛选，逗号分隔；只影响 table/csv，json 永远全字段 |

## 输入

证券代码必须带市场后缀，格式见 references/conventions/codes-input.md。

## 输出

json：一个扁平的字段字典，http 通道外面套了 `ErrorId` / `Value`，值全部是字符串。下面只节选常用字段，实际约 92 个键，顺序是字母序：

```json
{
  "ErrorId": "0",
  "Value": {
    "DynaPE": "119.51",
    "DTPrice": "46.04",
    "FCAmo": "0.00",
    "HisHigh": "116.61",
    "HisLow": "52.41",
    "Ltsz": "206.00",
    "PB_MRQ": "5.33",
    "RecentReleaseDate": "20230427",
    "ZAF": "-0.17",
    "ZAFPre20": "-3.69",
    "ZAFPreOneYear": "-37.96",
    "Zsz": "206.00",
    "ZTPrice": "69.06"
  }
}
```

- 日期是 `YYYYMMDD`，`0` 表示近期没有该事件。数值是字符串，参与计算前先转换。
- 全部字段的含义见 references/fields/more-info.md。
- table / csv：两列 `key, value`，`--fields` 在这里生效。

## 示例

```bash
# 52 周最高 / 最低，连估值一起看
tdxcli -f json market more-info 688318.SH

# 给人看：只看关心的几个字段
tdxcli market more-info 688318.SH --fields HisHigh,HisLow,DynaPE,PB_MRQ,DYRatio,Zsz

# 管道里取单个字段
tdxcli -f json market more-info 688318.SH | python -c "import sys,json; v=json.load(sys.stdin)['Value']; print(v['HisHigh'], v['HisLow'])"
```

## 已知行为

- `Zangsu1`–`Zangsu4`（分钟涨速）官方文档有列，但 http 通道不返回；`OpenZAF`（开盘涨幅）文档没列，但会返回。
- 判断涨停跌停用 `FCAmo`：大于 0 是涨停，小于 0 是跌停（官方口径）。
- 快照没有涨幅字段，当日涨跌幅也从这里取（`ZAF`）。
