# 透传目录：行情（16 个方法）

用法见 references/commands/call.md。参数名以官方文档的 Python 签名为准（本表「关键参数」列只列必填和常用的）。
「专用命令」列有值的优先用专用命令——它带了分页合并、预热等编排；表里的方法名仅供理解底层。
「副作用」列：只读 / 写客户端 / 交易。写客户端的方法执行前先征得用户确认；交易类不调用。
代码后缀见 references/constants/market-suffix.md，K 线周期与复权见 references/constants/kline-params.md。


## 已有专用命令（5 个）

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| get_market_data | 历史 K 线（开高低收、量额、复权因子）；单次上限 240000 条 | stock_list*、period*、start_time、end_time、count、dividend_type、fill_data | `{Value: {代码: {字段: [等长数组]}}}`，字段见 references/fields/kline.md | ✓ | 只读 | market kline |
| get_market_snapshot_batch | 多只证券实时快照（五档、内外盘、涨速、3 日涨幅） | stock_list*、field_list | `{Value: {代码: {字段…}}}`，字段见 references/fields/snapshot.md；每批 400 只分页 | ✓ | 只读 | market snapshot |
| get_trading_dates | 交易日列表；需客户端已下载上证指数（999999）盘后数据 | market*（暂固定 SH）、start_time、end_time、count | `{Date: […], ErrorId}` | ✓ | 只读 | market trading-dates |
| get_stock_info | 单只证券基本信息＋股本＋财务概要＋行业地域（约 60 字段） | stock_code*、field_list | 顶层扁平 `{字段: 值, ErrorId}`，字段见 references/fields/stock-info.md | ✓ | 只读 | market stock-info |
| get_more_info | 单只证券扩展信息（各周期涨幅、估值、封单、连板、龙虎榜日期族等，约 90 字段） | stock_code*、field_list | `{ErrorId, Value: {字段…}}`，字段见 references/fields/more-info.md | ✓ | 只读 | market more-info |

## 只能透传（11 个）

| 方法 | 用途 | 关键参数 | 返回要点 | http | 副作用 | 专用命令 |
|---|---|---|---|---|---|---|
| get_divid_factors | 分红送配历史（除权除息、配股、送转），只支持沪深京 | stock_code*、start_time、end_time（两端闭区间，可只给一侧） | http 是列式 `{Date[…], Type[…], Value[[红利,配股价,送转,配股]…], ErrorId}`，与 Python 版 DataFrame 形状不同；Date 是 `YYYYMMDD`，数值按每 10 股口径，Type：1 除权除息 / 11 扩缩股 / 15 重新调整 | ✓ | 只读 | — |
| get_market_snapshot | 单只证券实时快照（不批量） | stock_code*、field_list | 顶层扁平字段字典，含五档 Buyp/Buyv/Sellp/Sellv 数组 | ✓ | 只读 | — |
| get_ipo_info | 今天及以后的新股/新发债申购信息；ipo_type 0 新股、1 新发债、2 全部，ipo_date 0 今天、1 今天及以后 | ipo_type、ipo_date | `{ErrorId, Value: [{Code, Name, SGDate, SGPrice, SGCode, MaxSG, PE_Issue}]}` | ✓ | 只读 | — |
| get_relation | 个股所属板块（行业/地区/概念/风格/指数），查个股归哪个板块最快 | stock_code* | `{ErrorId, Value: [{BlockCode, BlockName, BlockType, GPNume}]}` | ✓ | 只读 | — |
| get_gb_info | 指定日期列表的股本数据；date_list 须从小到大 | stock_code*、date_list*、count | `{ErrorId, Value: [{Date, Zgb, Ltgb}]}`，Date 是数字 YYYYMMDD，股本单位是股 | ✓ | 只读 | — |
| get_gb_info_by_date | 时间段内每日股本；须先有该股日 K 线数据 | stock_code*、start_date*、end_date* | 同上，每个交易日一条 | ✓ | 只读 | — |
| get_pricevol | 批量取前收、现价、涨幅、总量，轻量全市场扫描用 | stock_list* | `{ErrorId, Value: {代码: {LastClose, Now, Zaf, Volume}}}` | ✓ | 只读 | — |
| get_exday_data | 日线资金统计：特大/大/中/小单 × 买卖主卖的 4×4 矩阵；需客户端专业分析权限 | stock_code*、count | `{ErrorId, Value: [{Date, CJBS, Vol, Amo, VolNum, BOrder…}]}`，Vol/Amo 是嵌套数组 | ✓ | 只读 | — |
| get_zdt_data | 涨跌停状态、封单、开板次数；需短线宝权限。**本机实测恒为 0，不可用**，判断涨停见下方实测记录 | stock_list* | `{ErrorId, Value: {代码: {ZDTStatusNow, FirstTimeZT, FDVolMaxZT…}}}` | ✓ | 只读 | — |
| get_stock_info_batch | 批量基本信息，返回的是单只版的字段子集 | stock_list*、field_list | `{Value: {代码: {字段…}}}`，每批 400 只分页 | ✓ | 只读 | — |
| get_more_info_batch | 批量扩展信息，字段随品种和权限有缺失 | stock_list*、field_list | 同上 | ✓ | 只读 | — |

## 实测记录

- 以上 16 个方法全部实测 http 网关支持（`✓`）。批量类返回带 `StockBatchPaged` 分页元数据；`call` 只取第一页，超 400 只要自己带 `stock_batch_start_index` 续页（专用命令已自动合并）。K 线是另一种分页：`has_more` / `next_stock_page_index`，续页参数 `stock_page_index` 的值取上一页的 `next_stock_page_index`（股票在列表里的下标，不是页号），每页几只随数据量变化。
- `get_divid_factors` 复现命令：`tdxcli -f json call get_divid_factors --params-json '{"stock_code": "688318.SH", "start_time": "", "end_time": ""}'`。返回三列式，`Value` 内每行是 `[红利, 配股价, 送转比例, 配股]` 四元数组，与官方文档 DataFrame 样本（列名 Type/Bonus/AllotPrice/ShareBonus/Allotment）形状不同。
- http 网关自己**不按 `start_time` / `end_time` 过滤 `get_divid_factors`**（实测传 2024 年的范围仍返回 2002 年起的全部 31 条，只有日期格式非法才报 `ErrorId=3`）。CLI 已自动适配：http 通道取回全量后按 `Date` 列过滤，两个通道返回同一范围（600519.SH 传 `20240101`~`20241231` 都是 2 条）。用 `-p` 传日期要套 JSON 引号（`-p 'start_time="20240101"'`），裸数字会被网关当成非法参数。
- `get_divid_factors` 数值是**每 10 股**口径（`Bonus=6.0` 即 10 派 6 元，实测与公开分红史一致）；返回**含已公告但尚未除权的预案行**（实测在除权日前一天能查到次日的 10 派 1 记录），解读时按 `Date` 与今天比较区分已实施/预案。
- **`get_zdt_data` 本机不可用于判断涨跌停**：对一个当天含 13 只涨停股的 2000 只股票池实测，`ZDTStatusNow` 全部是 `0`（接口不报错，可能需要短线宝权限）。判断涨停改用 `get_more_info_batch` 的 `FCAmo > 0`（官方口径），或用系统选股公式 `C128` 跑 `formula scan --kind xg --args 1`（实测两者基本一致）。
- `get_gb_info` / `get_gb_info_by_date` 的股本数值是股（如 256119472.0），不是文档表格里写的万股口径；官方 get_stock_info 里 `J_zgb` 才是万股。
- `get_market_snapshot_batch` 返回的每只记录没有 `RefreshTime` 字段（官方文档已注明 tq 版如此）。
- `get_market_data`、`get_stock_info`、`get_more_info`（含批量版）的 `field_list` 被 http 网关忽略，json 永远返回全字段；详见 references/conventions/channels.md。
