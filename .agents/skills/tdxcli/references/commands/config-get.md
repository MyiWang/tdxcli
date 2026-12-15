# config get —— 读取单个配置项的生效值与来源

按键名读一个配置项，输出 `key = value  (来源)`。写脚本取配置值用它，不用自己解析 `config show` 的表格；
要一次看全部或要改值，走 references/commands/config-show.md、references/commands/config-set.md。

## 语法

`tdxcli config get <key>`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `key` | 是 | — | 配置键，只有 4 个合法值：`channel` `http.url` `http.timeout` `tqcenter.path`，含义见 references/constants/config-keys.md |

## 输入

键名必须精确匹配（大小写敏感），不存在模糊匹配或前缀缩写。写错直接 exit 2，不会退回默认值——
宁可报错也不要猜配置，猜错的 `http.url` 会让你对着一个不存在的端口排查连接问题。

## 输出

一行文本：`key = value  (来源)`，`key =` 后、`(来源)` 前各有一个空格（`(来源)` 前是两个空格）。实跑样例：

```
$ tdxcli config get channel
channel = http  (default)

$ tdxcli config get tqcenter.path
tqcenter.path = C:\share\tdx_test\PYPlugins\user  (file)
```

来源含义同 `config show`：`default` / `file` / `env`，见 references/commands/config-show.md。

## 示例

```bash
# 确认当前通道
tdxcli config get channel

# 取 HTTP 网关地址，喂给别的工具
tdxcli config get http.url

# 脚本里拿数值（来源列自己剥掉）
tdxcli config get http.timeout | sed 's/  (default)$//'
```

## 已知行为

- 键名错误 → exit 2，报错里列出全部可用键（实跑验证）：
  ```
  [错误 exit=2] 未知配置键: 'badkey'，可用: channel, http.url, http.timeout, tqcenter.path
  ```
- 输出是给人看的一行文本，不受 `--format` / `-o` 影响。
- `http.timeout` 读出来是收敛后的浮点数（`30.0`）；来源为 `env` 时由环境变量字符串转成浮点，环境变量不是数字会报 exit 2。
- 环境变量为空字符串视为未设置，来源不会标成 `env`。
