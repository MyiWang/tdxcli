# 常量：K 线周期 period 与复权 dividend

## period（tqcenter 本地模式有效值）

`1m` `5m` `15m` `30m` `1h` `1d` `1w` `1mon` `1q` `1y`

（`5s/10s/fst/auc` 等仅云端公式有效，本地 CLI 不可用。分钟线需客户端 Level2 行情。）

## dividend 复权（market 域 str ↔ formula 域 int）

| CLI 传值（str） | formula int | 官方含义 | tqcenter 1.3.6 实测（2026-12-19） |
|---|---|---|---|
| none | 0 | 不复权 | 不复权；只有这种取法返回有效的 ForwardFactor |
| front | 1 | 前复权 | 减法复权：最新一根等于不复权价，往前把每次分红减掉、送转除掉 |
| back | 2 | 后复权 | 同一算法反向锚定：最早一根等于不复权价，往后把分红累加上去 |
| front_ratio | 3 | 等比前复权 | 与 front 逐值相同，等比复权没有生效 |
| back_ratio | 4 | 等比后复权 | 与 back 逐值相同 |

- `*_ratio` 与 `front` / `back` 相同这一点在 `market kline`、`formula scan`、`formula indicator` 三个入口、http 与 tqcenter 两个通道上都实测过。客户端升级后可能改变，用之前拿一只有分红史的股票对比首日收盘（等比复权不会出现负价）。
- `formula run-src`（formula_by_src）的 http 网关直接拒绝 3 / 4（ErrorId=10），见 references/commands/formula-run-src.md。

**算涨跌幅、波动率、回测只能用 `none`。** 减法复权在除权除息日之外的日涨跌幅与不复权不一致，高分红股票的前复权还会穿过 0。等比前复权价 = 不复权价 × `ForwardFactor`（`--dividend none` 时每根 K 线都带），用法和例外见 references/commands/market-kline.md。

**ForwardFactor 的有效条件**：`--dividend none` 时全量、指定区间、`--count N` 都有值，同一天的值不随取数窗口变；`front` 等复权取法下恒为 0。最新一根恒为 1.0，越往历史越远越小。要与客户端显示的前复权价格对上，仍需 `--count -1` 取全量。
