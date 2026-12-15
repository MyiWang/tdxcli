# 常量：配置键（`config get` / `config set` 的 KEY）

| 键 | 含义 | 取值与校验 | 默认值 | 对应环境变量 |
|---|---|---|---|---|
| `channel` | 数据通道 | `http` 或 `tqcenter` | `http` | `TDXCLI_CHANNEL` |
| `http.url` | HTTP JSON-RPC 地址 | 以 `http://` 或 `https://` 开头 | `http://127.0.0.1:17709/` | `TDX_RPC_URL` |
| `http.timeout` | HTTP 超时（秒） | 大于 0 的数字 | `30.0` | `TDXCLI_TIMEOUT` |
| `tqcenter.path` | tqcenter 包所在目录 | 目录路径，`~` 会展开；目录下没有 `tqcenter.py` 时只打印警告，不阻止保存 | 空 | `TDX_TQCENTER_PATH` |
| `account_tier` | 账户档位（能力预检用） | `普及版` / `普及增强版` / `专业版` | `普及版` | `TDXCLI_ACCOUNT_TIER` |

- 写入位置 `~/.tdxcli/config.json`，目录可用环境变量 `TDXCLI_CONFIG_DIR` 重定向。
- 键名写错 → exit 2，报错里会列出全部可用键。
- 环境变量和命令行选项的优先级高于配置文件：设了环境变量后 `config set` 不改变实际生效值，`config show` 的「来源」列会显示 `env`。
- `tqcenter.path` 通常是 `<通达信安装目录>/PYPlugins/user`。
