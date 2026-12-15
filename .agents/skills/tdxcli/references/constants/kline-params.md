# 常量：K 线周期 period 与复权 dividend

## period（tqcenter 本地模式有效值）

`1m` `5m` `15m` `30m` `1h` `1d` `1w` `1mon` `1q` `1y`

（`5s/10s/fst/auc` 等仅云端公式有效，本地 CLI 不可用。分钟线需客户端 Level2 行情。）

## dividend 复权（market 域 str ↔ formula 域 int）

| CLI 传值（str） | formula int | 含义 |
|---|---|---|
| none | 0 | 不复权 |
| front | 1 | 前复权 |
| back | 2 | 后复权 |
| front_ratio | 3 | 等比前复权；`formula run-src`（formula_by_src）的 http 网关拒绝该值（ErrorId=10），其余命令可用 |
| back_ratio | 4 | 等比后复权；同上 |

**数据解读注意**：`dividend_type=none` 时 K 线才返回有效的前复权因子 ForwardFactor；
与客户端对比前复权数值需 `--count -1` 取全量，否则不一致。
