# 约定：全局选项与配置

## 全局选项紧跟 `tdxcli`，写在子命令之前

全局选项属于 `tdxcli` 本身，子命令不认识它们。写到子命令后面会报 `No such option: -f`、exit 2，请求根本不会发出：

```bash
tdxcli -f json market kline 688318.SH --count 5      # 正确
tdxcli market kline 688318.SH --count 5 -f json      # 错误：exit 2
```

| 选项 | 取值 | 默认值 | 作用 |
|---|---|---|---|
| `-C` / `--channel` | `http` 或 `tqcenter` | 配置的 `channel`（初始为 `http`） | 选数据通道，见 references/conventions/channels.md |
| `--url` | 以 `http://` 或 `https://` 开头的地址 | 配置的 `http.url`（`http://127.0.0.1:17709/`） | HTTP JSON-RPC 地址；只对 http 通道生效 |
| `--timeout` | 大于 0 的秒数 | 配置的 `http.timeout`（`30.0`） | HTTP 超时；只对 http 通道生效 |
| `-f` / `--format` | `table`、`json`、`csv` | `table` | 输出格式，见 references/conventions/output-formats.md |
| `-o` / `--output` | 文件路径 | 不写则输出到 stdout | 结果写入文件；格式跟 `--format`，与扩展名无关 |

取值不合法（如 `--format xml`、`--timeout 0`、`--url ftp://x`）都是 exit 2。

## 同一项设置的四个来源

优先级从高到低：命令行选项 > 环境变量 > 配置文件 `~/.tdxcli/config.json` > 内置默认值。

| 配置键 | 环境变量 | 内置默认值 |
|---|---|---|
| `channel` | `TDXCLI_CHANNEL` | `http` |
| `http.url` | `TDX_RPC_URL` | `http://127.0.0.1:17709/` |
| `http.timeout` | `TDXCLI_TIMEOUT` | `30.0` |
| `tqcenter.path` | `TDX_TQCENTER_PATH` | 空 |

- 配置文件目录可用环境变量 `TDXCLI_CONFIG_DIR` 重定向；环境变量为空字符串时视为未设置。
- 查看与修改配置走 `config` 命令：references/commands/config-show.md、references/commands/config-get.md、references/commands/config-set.md。每个键的含义和校验规则见 references/constants/config-keys.md。

## 例外

`config show`、`config get`、`config set` 直接打印给人看的文本，不受 `--format` 和 `--output` 影响。
