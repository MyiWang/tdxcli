# config set —— 持久化设置一个配置项

按键校验并把值写进配置文件 `~/.tdxcli/config.json`。它与 `--url`、`--timeout`、`-C` 这类即席选项的分工：
一次覆盖用命令行选项，长期固定才落盘。写入前按键做格式校验，坏值进不了配置文件——
这保证后面所有命令不会因为一条手滑的配置集体趴窝。键的含义见 references/constants/config-keys.md。

## 语法

`tdxcli config set <key> <value>`

## 参数

| 参数 | 必选 | 默认 | 说明 |
|---|---|---|---|
| `key` | 是 | — | 配置键，4 个合法值：`channel` `http.url` `http.timeout` `tqcenter.path` |
| `value` | 是 | — | 配置值，按键校验，见下表 |

按键校验规则（校验失败一律 exit 2，不写文件）：

| key | value 要求 | 规范化 |
|---|---|---|
| `channel` | 枚举 `http` / `tqcenter` | 原样 |
| `http.url` | 以 `http://` 或 `https://` 开头 | 原样 |
| `http.timeout` | 大于 0 的数字 | 存成浮点数（`10` → `10.0`） |
| `tqcenter.path` | 目录路径 | 展开 `~` 为绝对路径；目录下没有 `tqcenter.py` 只打印警告，照常保存（允许先配置后安装） |

## 输入

- 写入目标固定为 `~/.tdxcli/config.json`（嵌套 JSON）；文件里已有的其他键原样保留，只更新这一个键。
- 测试或不想动真实配置时，用环境变量 `TDXCLI_CONFIG_DIR` 把写入重定向到别的目录：
  ```bash
  TDXCLI_CONFIG_DIR=/tmp/tdxcli_test_cfg tdxcli config set channel tqcenter
  ```

## 输出

一行确认：`已写入 key = value -> 路径`，路径是实际写入的配置文件。实跑样例：

```
已写入 channel = tqcenter -> C:\Users\WangM\.tdxcli\config.json
```

`tqcenter.path` 指向的目录缺 `tqcenter.py` 时先打警告再确认（实跑样例）：

```
[警告] 路径下未找到 tqcenter.py: C:\Users\WangM\somewhere\tqcenter.py（当前不可用，仅保存配置）
已写入 tqcenter.path = C:\Users\WangM\somewhere -> C:\Users\WangM\.tdxcli\config.json
```

## 示例

```bash
# 长期切到 tqcenter 通道（先配好 tqcenter.path，否则命令 exit 3）
tdxcli config set tqcenter.path 'C:\new_tdx\PYPlugins\user'
tdxcli config set channel tqcenter

# 改 HTTP 网关地址与超时（局域网转发场景）
tdxcli config set http.url http://192.168.1.10:17709/
tdxcli config set http.timeout 60

# 键或值不合法不会写文件（exit 2）
tdxcli config set channel bogus     # channel 不合法: 'bogus'，可选: http/tqcenter
tdxcli config set http.url ftp://x  # url 不合法: 'ftp://x'，应以 http:// 或 https:// 开头
tdxcli config set http.timeout 0    # timeout 必须大于 0: 0.0
```

## 已知行为

- **环境变量优先级更高，`config set` 不改变生效值。** 设了 `TDXCLI_CHANNEL=tqcenter` 后再
  `config set channel http`，文件里写入的是 `http`，但实际生效的仍是 `tqcenter`（`config show`
  来源列显示 `env`）。改不动生效值时先 `env | grep TDX` 查环境变量。
- 校验失败的报错样例（均在临时 `TDXCLI_CONFIG_DIR` 下实跑验证）：
  ```
  [错误 exit=2] channel 不合法: 'bogus'，可选: http/tqcenter
  [错误 exit=2] url 不合法: 'ftp://x'，应以 http:// 或 https:// 开头
  [错误 exit=2] timeout 必须大于 0: 0.0
  [错误 exit=2] timeout 需为数字（秒）: 'abc'
  [错误 exit=2] 未知配置键: 'unknownkey'，可用: channel, http.url, http.timeout, tqcenter.path
  ```
- 键名错误、值校验失败都不写文件，配置保持原样。
- 校验只管格式，不管可用性：`config set channel tqcenter` 不检查 `tqcenter.path` 是否已配置，
  配完通道不配路径，下一条数据命令会 exit 3。
- `tqcenter.path` 的「缺 tqcenter.py」警告打在 **stdout**（与「提示走 stderr」的通用约定不符），
  管道消费它的 stdout 时留意这行。
- 不受 `--format` / `-o` 影响。
