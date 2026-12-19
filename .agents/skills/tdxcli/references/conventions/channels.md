# 约定：数据通道（http / tqcenter）

| | `http`（默认） | `tqcenter` |
|---|---|---|
| 原理 | 向客户端的 HTTP JSON-RPC 网关发请求，默认 `http://127.0.0.1:17709/` | 在 Python 进程内 import 客户端目录里的 `tqcenter` 包 |
| 前提 | 通达信客户端已登录 | `tqcenter.path` 指向含 `tqcenter.py` 的目录，且 Python 环境装有 numpy、pandas |
| 配置 | `--url`、`--timeout` | `tdxcli config set tqcenter.path <客户端目录>/PYPlugins/user` |
| 适用 | 日常取数；可经端口转发远程访问 | http 网关没开放或行为不对的方法 |
| 切换 | `-C http`，或 `config set channel http` | `-C tqcenter`，或 `config set channel tqcenter` |

先判断该走哪条通道：日常用 http；遇到 `MCP不支持该tqcenter方法名`（exit 1）或下面的网关怪癖时换 `-C tqcenter`。

## 同一份数据在两个通道里的样子不同

解析 json 前先看用的哪个通道：

| 差异 | http | tqcenter |
|---|---|---|
| 包装 | 多数带 `ErrorId`、`Value` 和分页元数据 | 多数没有包装，直接是数据 |
| K 线 | `{"Value": {代码: {字段: [值…]}}}`，值全是字符串 | `{字段: {"index": [时间…], "columns": [代码…], "data": [[值…]]}}`（pandas DataFrame 的 split 形式），值是数字 |
| 日期 | `20261211` | `2026-12-11 00:00:00` |
| 交易日列表 | `{"Date": […], "ErrorId": "0"}` | 纯列表 `["20261211", …]` |
| 财务类 | `{"Value": {代码: {字段: …}}}` | `{代码: {字段: …}}`；`financial` 是每只证券一个 DataFrame |

table 和 csv 不受影响：渲染层把两种形状拉平成同样的列。

## http 网关的已知限制

- **只开放了一部分方法。** 没开放的报 exit 1 `MCP不支持该tqcenter方法名`，换 `-C tqcenter`。`call get_version` 就是一例。
- **`sector list` 返回的是自选股列表**，不是板块代码。要板块代码用 `sector stocks --market 10`（同一份数据），或 `-C tqcenter sector list`。
- **会忽略部分方法的 `field_list`**（快照批量、`get_stock_info`、`get_more_info` 及它们的批量版），json 里永远是全字段。`--fields` 只影响 table/csv，见 references/conventions/output-formats.md。
- **财务族方法的参数名是 `table_list`**，不是 Python 版的 `field_list`。CLI 已自动适配，`finance query` 和 `call` 都不用管。
- **`get_divid_factors` 的 `start_time` / `end_time` 网关只校验格式、不拿来过滤**，原样返回全量记录；Python 版会按日期过滤。CLI 已自动适配：http 通道取回后按 `Date` 列过滤（两端闭区间），两个通道返回同一范围。
- **`call` 只发一次请求，不翻页。** 响应里 `has_more_stock_batch` 或 `has_more` 为 `true` 时只拿到了第一页，要自己带 `stock_batch_start_index`（批量类，偏移量）或 `stock_page_index`（K 线，取上一页的 `next_stock_page_index`，是股票下标不是页号）再调。`market kline`、`market snapshot`、`formula scan`、`finance query`、`sector stocks`、`sector members` 没有这个问题，Service 层已自动合并，取不完会 exit 1 而不是返回部分数据。

## 远程或局域网访问

客户端的 17709 端口只绑定 127.0.0.1，别的机器连不上。在客户端所在机器做端口转发（`netsh interface portproxy` 或 SSH 隧道），再把转发地址配进去：

```bash
tdxcli config set http.url http://<转发地址>:17709/
```
