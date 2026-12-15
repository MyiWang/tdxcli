# config show —— 查看全部生效配置及来源

显示 4 个配置键当前真正生效的值，并标注每个值来自哪一层（`default` / `file` / `env`）。
排查「我明明改了配置为什么没生效」先跑它：来源是 `env` 说明被环境变量压住了，改配置文件没用；
来源是 `default` 说明配置文件里根本没写这个键。键的含义与优先级规则见 references/constants/config-keys.md 和 references/conventions/global-options.md。

## 语法

`tdxcli config show`

无参数。它是 config 三兄弟里唯一不需要任何输入的：`config get` 查单个键，`config set` 改键，见 references/commands/config-get.md、references/commands/config-set.md。

## 参数

无。

## 输入

无。不连网、不碰通达信客户端，客户端没启动也能跑。

## 输出

rich 表格，三列 `key / value / 来源`，标题里带配置文件路径。实跑样例：

```
    tdxcli 生效配置（C:\Users\WangM\.tdxcli\config.json）
┌───────────────┬──────────────────────────────────┬─────────┐
│ key           │ value                            │ 来源    │
├───────────────┼──────────────────────────────────┼─────────┤
│ channel       │ http                             │ default │
│ http.url      │ http://127.0.0.1:17709/          │ default │
│ http.timeout  │ 30.0                             │ default │
│ tqcenter.path │ C:\share\tdx_test\PYPlugins\user │ file    │
└───────────────┴──────────────────────────────────┴─────────┘
```

- 来源三种：`default`（内置默认值）/ `file`（配置文件）/ `env`（环境变量覆盖，优先级最高）。命令行选项（`-C`、`--url`、`--timeout`）比 env 还高，但那是一次性的，不在这里显示。
- 标题里的路径就是 `config set` 会写入的文件；设了 `TDXCLI_CONFIG_DIR` 时标题随之变化，用它可以确认重定向是否生效。
- 行的顺序固定：`channel`、`http.url`、`http.timeout`、`tqcenter.path`。

## 示例

```bash
# 看当前生效配置：改完配置后先跑这个确认
tdxcli config show

# 确认 TDXCLI_CONFIG_DIR 重定向指向了测试目录（隔离测试 config set 用）
TDXCLI_CONFIG_DIR=/tmp/tdxcli_test_cfg tdxcli config show

# 环境变量是否压住了配置文件：来源列显示 env 即是
TDXCLI_CHANNEL=tqcenter tdxcli config show
```

## 已知行为

- **不受 `--format` 和 `-o` 影响**：无论传什么都打印同一张表，`-o` 也不会生成文件。全局选项本身仍会被校验（`tdxcli -f xml config show` 照样 exit 2）。
- 标题里的路径可能被窄终端折行，复制路径时注意它是完整一行。
- `TDXCLI_CONFIG_DIR` 指向的目录不存在时标题照常显示该路径，各键来源多为 `default`（读不到文件按无文件处理）。
