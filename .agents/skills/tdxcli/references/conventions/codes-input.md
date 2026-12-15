# 约定：证券代码与代码列表

## 代码格式：`代码.市场后缀`

| 例子 | 说明 |
|---|---|
| `688318.SH` | 沪市股票 |
| `000001.SZ` | 深市股票 |
| `830799.BJ` | 北交所股票 |
| `113050.SH` | 沪市可转债 |
| `000016.SH` | 上证 50 指数 |
| `880081.SH` | 板块指数（`sector members` 用） |

- 4–8 位字母数字 + `.` + 市场后缀；后缀大小写不敏感，`688318.sh` 会被规范成 `688318.SH`。
- 格式不合法 → exit 2，报 `证券代码 格式不合法`。完整后缀表和常见错误见 references/constants/market-suffix.md。

**后缀写错不会报错。** `600000.SZ`（600xxx 属沪市）格式合法、校验通过，但服务端找不到证券，
返回的 JSON 里 `KlineTotal` 是 `{"600000.SZ": 0}`，数据为空数组。结果为空时先核对后缀。

## 代码列表：位置参数或 --codes-file

接受多只代码的命令：`market kline`、`market snapshot`、`formula scan`、`formula run-src`、`finance query`。

| 写法 | 例子 | 适用 |
|---|---|---|
| 位置参数，空格分隔 | `market kline 688318.SH 000001.SZ` | 少量代码 |
| `--codes-file <文件>` | `--codes-file codes.txt` | 大列表 |
| `--codes-file -` | `... --codes-file - < codes.txt` | 管道或重定向 |

- 位置参数与 `--codes-file` 只能给一个：同时给 → exit 2；两个都不给 → exit 2。
- 文件格式：每行一个代码；一行多个用逗号、空格或全角逗号分隔也可以；`#` 开头的行是注释；空行忽略；允许 UTF-8 BOM。
- 文件里只要有一个词不符合代码格式，整条命令 exit 2，不会静默跳过。所以**不能把带表头的 CSV 直接喂进去**（见下一节的管线）。

**命令行上的代码总量上限约 32KB**（Windows 调外部程序的上限是 32767 字符，约合 3000 只代码），超了报 `Argument list too long`。
代码多时用文件或 stdin，没有长度限制；一次取全市场（约 5500 只）也走这条路。

## 代码列表从哪来：sector stocks 落盘再回流

`sector stocks --list-type 0` 给出某个分类的全部代码（分类号见 references/constants/sector-classification.md）。
它落盘的 CSV 首行是表头 `value`，喂给 `--codes-file` 前要去掉这一行。分类列表直接用管道串起来即可，不必先落盘：

```bash
# 沪深300 成份股（300 只）→ 批量快照，一条管道完成
tdxcli -f csv sector stocks --market 23 --list-type 0 | tail -n +2 | tdxcli -f json market snapshot --codes-file -

# 全部 A 股（约 5500 只）先存成文件，反复使用
tdxcli -f csv -o all_codes.csv sector stocks --market 5 --list-type 0
tail -n +2 all_codes.csv | tdxcli -f json formula scan UPN --codes-file - --kind xg --args 3 --count 10
```

```powershell
Get-Content all_codes.csv | Select-Object -Skip 1 | tdxcli -f json formula scan UPN --codes-file - --kind xg --args 3 --count 10
```
