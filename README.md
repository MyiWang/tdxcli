# 通达信 TdxQuant 量化平台学习整理（tqcenter 专注版）

> 来源: https://help.tdx.com.cn/quant/ ｜ 范围: tqcenter 本地客户端模式（已排除 tdxaidata 接口相关内容）
> 文档快照: 2026-12-14 导入（`docs/implementing/261214/`，官方内容最新至 2026-12-11 内测）；**快照登记与同步流程见 [docs/README.md](docs/README.md)**

---

## 一、平台是什么

TdxQuant（TQ）是财富趋势（通达信）官方的 Python 量化投研平台，提供 **数据 → 信号 → 回测 → 模拟/实盘交易** 全链路。核心包是随通达信客户端安装的 `tqcenter.py`（位于客户端目录 `PYPlugins\user\` 下，勿删勿改）。

## 二、三种运行模式（重点理解）

| 模式 | 依赖 | 特点 |
|---|---|---|
| **tqcenter（本仓库专注）** | 需先启动并登录通达信客户端（金融终端/专业研究/量化模拟版/期货通） | 数据从本地客户端取（盘后数据下载），板块管理/客户端交互/预警/交易信号只有此模式支持；策略脚本本地运行，代码私密安全 |
| tqserver（= tdxaidata） | 不依赖客户端，pip 安装 `tdxaidata`，按积分付费 | 跨平台（Win/mac/Linux），服务端取数。**按用户要求已忽略** |
| Lambda（附录） | Windows + 客户端 | 云端生命周期式策略框架（init/handle_bar/order），云回测官方撮合。与 tqcenter 脚本模式**不同体系**，仅作参考 |

tqcenter 另支持 **HTTP 方式调用**：POST `http://127.0.0.1:17709/`，JSON-RPC 风格 `{"method": "get_market_data", "params": {...}}`，适合非 Python 环境或 AI Agent 直连。

## 三、环境与初始化

- Python 64 位 3.7~3.14，建议 **3.13**；需加入 PATH
- IDE：VSCode/PyCharm/Trae；常用库 numpy/pandas/vectorbt/backtrader/ta-lib/matplotlib
- 客户端"系统→盘后数据下载"下载日线/分钟线（tqcenter 模式数据量的上限=盘后下载的数据个数；分钟线需 Level2 行情）
- 脚本可放任意目录，import 前 `sys.path.append('C:/new_tdx64/PYPlugins/user')` 即可

**固定骨架：**

```python
import sys
sys.path.append('C:/new_tdx64/PYPlugins/user')  # 不在 PYPlugins/user 下运行时才需要
from tqcenter import tq
from tqcenter import tqconst

tq.initialize(__file__)   # 必须且只能调用一次（同文件不可多次/并行重复运行）
# ...业务逻辑...
tq.close()
```

## 四、函数清单（tq.*，共约 80 个）

### 通用函数（docs/implementing/261214/02_通用函数/）
`initialize` 初始化、`refresh_cache(force=True)` 刷新行情缓存、`refresh_kline` 刷历史K线、
`subscribe_hq(stock_list, callback)` 订阅实时行情（≤100只；回调只通知不帯数据，需自行取数）、`unsubscribe_hq`、`get_subscribe_hq_stock_list`、
`send_message` 发消息到TQ策略界面、`send_warn` 发预警信号（bs_flag='2'双击只打开个股不弹下单）、`send_file`、`send_bt_data`、`print_to_tdx`、`exec_to_tdx`（调客户端功能/打开个股页）、`get_mainwnd_info`、`set_mainwnd_gp`（设主窗口股票）、`get_match_stkinfo` 证券检索、`download_file`、`get_version`

### 行情类（docs/implementing/261214/03_行情类信息/）
- `get_market_data(field_list, stock_list, period, start_time, end_time, count, dividend_type, fill_data)` **核心函数**
  返回 `{field: DataFrame(index=股票, columns=时间)}`；一次最多 24 万条；count=-1 取全量（前复权对比客户端需全量数据）
- `get_market_snapshot` 快照、`get_pricevol` 批量价量、`get_zdt_data` 涨跌停、`get_exday_data` 日线统计（资金流）、`get_divid_factors` 分红送配、`get_stock_info` / `get_more_info` 基本信息、`get_gb_info(_by_date)` 股本、`get_trading_dates` 交易日、`get_ipo_info` 新股、`get_stock_list` 所属板块、批量版 `*_batch`
- 配套工具：`price_df(df, 'Close', column_names)` 取宽表

### 财务类（docs/implementing/261214/04_财务类数据/）
`get_financial_data(_by_date)` 专业财务、`get_gpjy_value(_by_date)` 股票交易数据、`get_bkjy_value(_by_date)` 板块交易数据、`get_scjy_value(_by_date)` 市场交易数据、`get_gp_one_data` 单项财务

### 板块与成份股（docs/implementing/261214/05、06）
- 读：`get_stock_list(domain)` 系统分类成份股、`get_sector_list` 板块列表、`get_sector_list_ds` 扩展市场板块、`get_stock_list_in_sector` 板块成份股
- 写（自定义板块）：`create_sector` / `delete_sector` / `rename_sector` / `clear_sector`、`get_user_sector`、`send_user_block(block_code, stocks, show)` 选股入板块、`del_user_block`、`get_stock_mark` 股票标记

### ETF/可转债（docs/implementing/261214/07）
`get_trackzs_etf_info`、`get_kzz_info(_batch)`

### 调用通达信公式（docs/implementing/261214/08，tqcenter 特色）
- 计算前置：`formula_set_data_info(stock_code, stock_period, count, dividend_type)` 设置喂给公式的K线（**count 必须覆盖公式最大参数周期，否则出 None**）
- 单票：`formula_zb`（技术指标）/ `formula_xg`（条件选股）/ `formula_exp`（专家系统）
- 批量：`formula_process_mul_xg/zb/exp`（全市场扫描）、`formula_by_src` / `formula_by_file`（直接跑公式源码/文件，支持回测模式）
- 管理：`formula_get_all` / `formula_get_info` / `formula_set`（编辑用户公式）、`formula_format_data`、`formula_set_data` / `formula_get_data`（公式↔Python 双向数据互通）

### 交易函数（docs/implementing/261214/09）
```python
acc = tq.stock_account(account='资金账号', account_type='STOCK')  # >0 有效；tqcenter 模式须先在客户端登录账户
res = tq.order_stock(account_id=acc, stock_code='688318.SH',
                     order_type=tqconst.STOCK_BUY, order_volume=200,   # 0买 1卖；信用/ETF/期货/期权各有常量
                     price_type=tqconst.PRICE_MY, price=160.0)          # 0自填 1市价 2涨停 3跌停
# 返回 Value: 0失败 / 1待用户确认（实盘默认弹窗确认）/ 2成功, Wtbh 委托号
```
查询：`query_stock_asset` 资产、`query_stock_orders` 委托、`query_stock_positions` 持仓、`query_history_trade` 历史成交、`cancel_order_stock` 撤单。
account_type: STOCK/CREDIT/FUTURE/OPTION/HKUS。实盘自动下单需券商开通支持 TQ 的版本；模拟账号来自 mockweb.tdx.com.cn。

## 五、关键常量（docs/implementing/261214/11_常量枚举/）

- **市场后缀**：`.SZ(0) .SH(1) .BJ(2) .NQ(44) .HK(31) .US(74) .CFF(47中金) .SHF(30) .DCE(29) .CZC(28) .OF(33) .IB(90债券)` 等 30+
- **period**：`1m 5m 15m 30m 1h 1d 1w 1mon 1q 1y`（+ 云端公式专用 `5s/10s/15s/20s/fst/auc`）
- **dividend_type**：`none / front / back / front_ratio / back_ratio`（等比复权 2026-12 新增；tqcenter 1.3.6 实测 `*_ratio` 与 `front` / `back` 逐值相同，未生效）
- **domain 常用**：6 沪深京A股、8 科创板、12 北交所、14 创业板；板块域 10000 综合板块、10004 概念、10005 风格、10006 地区、10008~10010 研究行业一/二/三级

## 六、回测与示例（docs/implementing/261214/12~14）

tqcenter 无内置回测引擎，官方路线 = **tq 取数 + vectorbt/backtrader 回测**（"回测及模拟交易"章节即 VBT 金叉死叉完整示例）。Lambda 云回测是另一体系（附录）。
场景化示例：选股入板块、订阅涨幅突破预警、调仓信号快速买卖、VBT回测出图、MACD初选+竞价异动。

## 七、易踩的坑（FAQ 提炼）

1. `initialize(__file__)` 同一文件不能多次调用；同位置带 initialize 的脚本不能同时运行两个实例（1.3.0 起部分放开）
2. 前复权数值与客户端不一致 → 必须 `count=-1` 取全量数据再对比
3. 公式计算返回 None → `count` 没覆盖公式最大参数周期
4. 盘中短间隔轮询数据前记得 `tq.refresh_cache(force=True)`
5. `subscribe_hq` 回调不含行情数据，收到通知后要自己调接口取
6. 多只股票代码必须各自一个字符串，不能写在一个字符串里逗号分隔
7. `TPythClient.dll` 报错 → 检查同目录 `tdxrpcx64.dll` 被杀软误杀
8. 市价单弹窗显示涨停价属正常（确认机制+委托方式分离）；可转债不支持市价
9. 实盘下单默认弹窗人工确认（notify 参数/客户端设置可调）；自动下单需券商版本支持

## 八、本地文档索引

快照目录化管理（登记与同步流程）：[docs/README.md](docs/README.md)。基线快照 = `docs/implementing/261214/`。

| 目录 | 内容 | 页数 |
|---|---|---|
| docs/implementing/261214/01_概述 | 简介、版本更新(至2026-12-11)、Python/终端安装、快速开始 | 6 |
| docs/implementing/261214/02_通用函数 | 初始化/缓存/订阅/客户端交互 17 函数 | 18 |
| docs/implementing/261214/03_行情类信息 | K线/快照/基本信息/股本/涨跌停等 16 函数 | 17 |
| docs/implementing/261214/04_财务类数据 | 专业财务/交易数据 9 函数 | 10 |
| docs/implementing/261214/05_分类板块成份股 | 4 函数 | 5 |
| docs/implementing/261214/06_自选股自定义板块 | 9 函数 | 9 |
| docs/implementing/261214/07_ETF可转债期货 | 3 函数 | 4 |
| docs/implementing/261214/08_调用通达信公式 | 公式计算/批量/源码 12 函数 | 12 |
| docs/implementing/261214/09_交易函数 | 账户/下单/查询/撤单 7 函数 | 8 |
| docs/implementing/261214/10_HTTP方式调用 | 127.0.0.1:17709 JSON-RPC | 1 |
| docs/implementing/261214/11_常量枚举 | 市场/复权/周期/委托类型/domain | 1 |
| docs/implementing/261214/12_回测及模拟交易 | 量化入门 + VBT 示例 | 1 |
| docs/implementing/261214/13_数据获取示例 | 中证2000日K线批量示例 | 1 |
| docs/implementing/261214/14_场景化示例 | 5 个完整策略示例 | 6 |
| docs/implementing/261214/15_AI平台与技能 | TQ-Local 等 5 技能套件对比（AI Agent 用） | 3 |
| docs/implementing/261214/16_常见问题 | 15+ FAQ | 1 |
| docs/implementing/261214/附录_Lambda平台函数 | Lambda 生命周期框架 51 页（参考） | 51 |
| docs/implementing/261214/附录_公众号文章 | 2 篇 TQ 相关文章（其余 13 篇 TdxAiData 文章已按需求排除） | 3 |

共 **157 页**。每个 md 文件头部保留了原文链接。

---

## 九、tdxcli 使用（本仓库新增的 CLI 工具）

基于 MVC 分层（Controller 参数校验 → Service 业务编排 → DAO 取数 → View 渲染）调用 TdxQuant 能力的命令行工具，支持 **双通道**：

| 通道 | 依赖 | 适用场景 |
|---|---|---|
| `http`（默认） | 通达信客户端运行中，HTTP JSON-RPC `127.0.0.1:17709`（docs/implementing/261214/10） | 通用推荐；局域网/远程经 portproxy 或 SSH 隧道转发后改 `http.url` 即可（实测 17709 仅绑定 127.0.0.1） |
| `tqcenter` | 客户端目录 `PYPlugins/user`（含 tqcenter.py） | 需要完整 tq.* 函数集（含 HTTP 网关未覆盖的方法） |

### 安装

```bash
pip install -e "C:\share\tdx_quant"        # 依赖 typer/rich/httpx 自动安装
# 开发含测试: pip install -e "C:\share\tdx_quant[dev]"  →  pytest
```

### 双通道配置

```bash
tdxcli config show                                    # 查看生效配置及来源
tdxcli config set channel tqcenter                    # 切换通道
tdxcli config set tqcenter.path C:/new_tdx64/PYPlugins/user
tdxcli config set http.url http://192.168.1.50:17709/ # 远程转发地址
# 环境变量即席覆盖（优先级高于配置文件）: TDXCLI_CHANNEL / TDX_RPC_URL / TDX_TQCENTER_PATH / TDXCLI_TIMEOUT
# 命令行即席覆盖（优先级最高，需写在子命令之前）: tdxcli -C tqcenter -f json ...
```

### 命令示例（Phase 1）

```bash
tdxcli market kline 688318.SH 000001.SZ --count 20 --dividend front   # 日K（多股票自动分页聚合；复权价不能直接算收益率，见「已知差异」）
tdxcli market kline 688318.SH --fields Date,Open,Close,Volume --count 5
tdxcli market snapshot 688318.SH --fields Now,Volume                  # 实时快照
tdxcli market trading-dates --count 10                                # 交易日
tdxcli market stock-info 688318.SH --fields Name,HSStockKind          # 证券基本信息
tdxcli call get_market_data --params-json '{"stock_list":["688318.SH"],"count":5,"period":"1d"}'
                                                                      # 透传任意 tq.* 函数（兜底全部 80 个）
```

全局 `--format table|json|csv`（JSON 为服务端原始数据无损输出，**`--fields` 过滤只作用于 table/csv**）；退出码：0 成功 / 1 tdx 业务错误 / 2 参数错误 / 3 连接失败。

### 字段过滤与输出到文件

```bash
tdxcli market kline 688318.SH --count 5 --fields Date,Close          # 只输出这两列（table/csv）
tdxcli --format csv -o kline.csv market kline 688318.SH --count 20   # 落盘 CSV（utf-8-sig，Excel 直开不乱码）
tdxcli --format json -o kline.json market kline 688318.SH --count 20 # 落盘 JSON（无损，含全部字段）
# 注意：--output/-o 是全局选项，需写在子命令之前；输出格式永远跟 --format（默认 table），
# 文件扩展名不决定格式；落盘时 stdout 保持干净（便于管道复用），表格落盘用固定宽度防截断。
```

### 分期路线

- **Phase 1（已完成）**：双通道骨架、config 命令、`call` 透传、market 域（kline/snapshot/trading-dates/stock-info）
- **Phase 2（已完成）**：formula 公式域 + Service 预热引擎（indicator 单票两步预热编排 / scan 批量自动预热 count / run-src 源码 / list / info；实测 HTTP 网关同样支持 formula 方法）
- **Phase 3（已完成）**：finance 财务域（financial/gp-one/gpjy/bkjy/scjy）、sector 板块读域（stocks/list/members）、etf 域（trackzs/kzz）
- **Phase 4（已完成）**：trade 只读查询域（资产/委托/持仓/历史成交；**不下单**——CLI 不封装 order_stock/cancel_order_stock）

### 交易只读查询示例（Phase 4）

```bash
tdxcli trade query asset --account 80012873                        # 账户资产
tdxcli trade query positions -a 80012873                           # 持仓
tdxcli trade query orders -a 80012873 --cancelable-only            # 可撤委托
tdxcli trade query history -a 80012873 --code 688318.SH            # 历史成交（按股票过滤）
# 前提：资金账号已在通达信客户端登录；账号类型 --account-type STOCK/CREDIT/FUTURE/OPTION/HKUS
```

### 大股票列表输入（绕开命令行长度限制）

Windows 命令行上限 32KB（CreateProcess），全市场 5000+ 只代码无法放单条命令。
`market kline / snapshot`、`formula scan / run-src`、`finance query`、`call --params-json`
均支持从文件或 stdin 读取：

```bash
tdxcli market kline --codes-file codes.txt --count 5      # 每行一个代码，支持 # 注释与逗号/空格分隔
Get-Content codes.txt | tdxcli market kline --codes-file - --count 5     # PowerShell 管道（stdin）
tdxcli formula scan UPN --codes-file - --kind xg < codes.txt              # 重定向
echo '{"stock_list":["688318.SH"],"count":5}' | tdxcli call get_market_data --params-json -
```

- `formula scan` 超过 500 只（tdx 单批上限）时 Service 层**自动分批调用并合并结果**，无需手工拆分；
- kline/snapshot 的大列表由 Service 层的股票分页聚合自动处理。网关的每页只数不固定（轻请求每页 100 只；300 只全量日线实测每页 3 只、要翻 100 页、约 3 分钟），CLI 取完所有页才输出，取不完（exit 1）也不返回部分数据；合并后按请求清单核对，有证券没返回时在 stderr 提示；
- Python 代码生成列表的典型流水线：`python gen_codes.py > codes.txt` 后按上述方式使用。

### 财务 / 板块 / ETF 示例（Phase 3）

```bash
tdxcli sector stocks --market 23                      # 沪深300成份股（5=所有A股 / 27=中证2000 等）
tdxcli sector list                                    # A股板块列表（--ds 扩展市场）
tdxcli sector members 881355                          # 板块成份股
tdxcli finance query gp-one 688318.SH --fields GO1    # 单项财务（字段为 tdx 系统码，见 docs/implementing/261214/04 或 .agents/skills/tdxcli/references/finance/）
tdxcli finance query scjy --fields SC1,SC2,SC3 --start 20251201 --end 20251205  # 市场交易数据（--fields 必填）
tdxcli etf trackzs 000016.SH                          # 跟踪上证50的 ETF 全列表
tdxcli etf kzz 113050.SH                              # 可转债信息（需客户端已下载可转债数据包）
```

### 公式域示例（Phase 2）

```bash
tdxcli formula indicator MACD 688318.SH --args 12,26,9          # 单票指标（自动预热 250 根，双通道可用）
tdxcli formula indicator MA 688318.SH --warmup 500              # 显式预热覆盖
tdxcli formula scan UPN 688318.SH 000001.SZ 600519.SH --args 3 --kind xg --count 10   # 批量选股
tdxcli formula run-src 'UP3:UPNDAY(CLOSE,3);' 688318.SH --count 100 --kind xg         # 临时源码
tdxcli formula list                                             # 系统公式列表
tdxcli formula info MACD                                        # 公式参数表（预热决策依据）
```

**预热纪律**（docs/implementing/261214/08 + docs/implementing/261214/14 实战）：count 必须 ≥ 公式最大参数周期，递归指标不低于 250。
CLI 自动执行：显式 `--warmup` > 默认 250 > 地板（最大参数×2）。批量 scan 的 `--count` 缺省时同样走预热计算。

**已知差异**（tdx 服务端行为，rawdata 忠实透传）：
- 公式参数为空时部分公式线可能返回 null（如 MA 缺省 8 参数时 MA1），显式传 `--args` 可避免——建议总是显式传参；
- 批量公式 `scan` 存在独立批次分页（`has_more_stock_batch`），Service 层已自动合并；
- 条件选股（xg）只返回命中股票，未命中时结果为空属正常；
- `finance query` 的 HTTP 网关参数名是 `table_list`（Python 版是 `field_list`），CLI 已自动适配，五个 kind 在 HTTP 通道均可用；所有 kind 都必须显式传 `--fields`，不传返回空且不报错；
- `get_divid_factors` 的 `start_time` / `end_time` HTTP 网关只校验格式、不拿来过滤（Python 版会过滤），CLI 在 HTTP 通道取回后按 `Date` 列补过滤，两个通道返回同一范围；
- **复权价不能直接算收益率**（tqcenter 1.3.6 实测，两个通道一致）：`front` / `back` 是减法 / 加法复权，除权除息日之外的日涨跌幅与不复权不一致，高分红股票的前复权会穿过 0（600519.SH 全量 6067 根里 3617 根收盘为负，CLI 遇到 ≤0 的复权价格会在 stderr 警告）；`front_ratio` / `back_ratio` 与它们逐值相同，等比复权未生效。算涨跌幅、波动率、回测用 `--dividend none`：等比前复权价 = 不复权价 × `ForwardFactor`（30 只沪深300成分股实测与按分红记录逐次累乘的结果吻合，除权日落在停牌期内的股票除外）；
- `etf kzz` 需客户端先在盘后数据下载中下载可转债数据包，否则返回空/异常。

