# 字段字典：证券基本信息 get_stock_info（market stock-info）（共 62 个字段）

`market stock-info <代码>` 的返回字段，全部是字符串。股本单位是万股，财务单位是万元。指数、ETF、板块指数也返回同名字段（股本财务类是 0 或占位值），品种类型看 `HSStockKind`。

## 基础信息与归属

| 字段 | 说明 |
|---|---|
| Name | 证券名称 |
| Unit | 交易单位 |
| VolBase | 量比的基量 |
| MinPrice | 最小价格变动 |
| XsFlag | 价格小数位数 |
| Fz[8] | 开收市时间（8 元素列表，前 4 个是分钟数：570=09:30、690=11:30、780=13:00、900=15:00） |
| DelayMin | 延时分钟数 |
| QHVolBaseRate | 期货期权的每手乘数 |
| HKVolBaseRate | 港股/日股/新加坡股 每手股数 |
| BelongHS300 | 是否属于沪深300 |
| BelongHasKQZ | 是否含可转债 |
| BelongRZRQ | 是否是融资融券标的 |
| BelongHSGT | 是否属于沪深股通 |
| IsHKGP | 是否是港股 |
| IsQH | 是否是期货 |
| IsQQ | 是否是期权 |
| IsSTGP | 是否是ST股票 |
| IsQuitGP | 是否是退市整理板股票 |
| TodayDRFlag | 当天是否有除权除息(沪深京)：1=分红, 2=送转股, 3=分红+送转股, 4=配股 |
| HSStockKind | 沪深京品种类型 0:指数,1:A股主板,2:北证A股,3:创业板,4:科创板,5:B股,6:债券,7:基金,8:权证,9:其它,10:非沪深京品种 |

## 股本与财务摘要

| 字段 | 说明 |
|---|---|
| ActiveCapital | 流通股本(万股) |
| J_zgb | 总股本(万股) |
| J_bg | B股(万股) |
| J_hg | H股(万股) |
| J_zzc | 总资产(万元) |
| J_ldzc | 流动资产(万元) |
| J_gdzc | 固定资产(万元) |
| J_wxzc | 无形资产(万元) |
| J_ldfz | 流动负债(万元) |
| J_cqfz | 少数股东权益(万元) |
| J_zbgjj | 资本公积金(万元) |
| J_jzc | 股东权益/净资产(万元) |
| J_yysy | 营业收入(万元) |
| J_yycb | 营业成本(万元) |
| J_yszk | 应收账款(万元) |
| J_yyly | 营业利润(万元) |
| J_tzsy | 投资收益(万元) |
| J_jyxjl | 经营现金净流量(万元) |
| J_zxjl | 总现金净流量(万元) |
| J_ch | 存货(万元) |
| J_lyze | 利润总额(万元) |
| J_shly | 税后利润(万元) |
| J_jly | 净利润(万元) |
| J_wfply | 未分配利润(万元) |
| J_jyl | 净资产收益率(%) |
| J_mgwfp | 每股未分配 |
| J_mgsy | 每股收益（折算为全年） |
| J_mgsy2 | 季报每股收益 (财报中提供的每股收益) |
| J_mggjj | 每股公积金 |
| J_mgjzc | 每股净资产 |
| J_mgjzc2 | 季报每股净资产 (财报中提供的每股净资产) |
| J_gdqyb | 股东权益比 |
| J_gdrs | 股东人数 |
| J_HalfYearFlag | 报告期月份(3,6,9,12) |
| J_start | 上市日期 |

## 行业与板块

| 字段 | 说明 |
|---|---|
| tdx_dycode | 通达信地域代码 |
| tdx_dyname | 通达信地域 |
| rs_hycode_sim | 通达信行业代码 |
| rs_hyname | 通达信行业 |
| blockzscode | 所属的行业板块指数代码 |
| underly_setcode | 标的市场代码(比如：当前ETF跟踪的指数市场) |
| underly_code | 标的代码(比如：当前ETF跟踪的指数代码) |
