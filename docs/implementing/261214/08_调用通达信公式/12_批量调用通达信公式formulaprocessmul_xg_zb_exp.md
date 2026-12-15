# 批量调用通达信公式formulaprocessmul_xg/zb/exp

> 来源: https://help.tdx.com.cn/quant/docs/markdown/mindoc-1h3hrvkp4sc0g/mindoc-1h4ad5lisvdfg.html
> 章节: 08_调用通达信公式

###  批量调用通达信公式formula_process_mul_xg/zb/exp

####  描述

批量调用通达信公式，无需使用 `formula_set_data` 和 `formula_set_data_info` 提前设置，这两个接口的设置对批量调用也不生效。

注：如果是 tqcenter 本地模式，需要有 Level2 行情，才能支持分钟线周期的公式计算。  
注：如果是 tqserver/tdxaidata 模式，才支持 5s、10s、15s、20s、fst、auc 等周期的公式计算。如果参与计算的数据太多且品种很多，则容易执行超时造成得不到计算结果，所以务必减少数据个数（count、start_time、end_time 控制）和品种个数（domain、data_source 或 stock_list 控制）。日线以下周期最多支持 2400 个数据进行计算。  
注：此三个函数支持的formula_name为通达信系统的缺省公式，各种通达信客户端的公式管理器中都可以看到。

其中 `formula_process_mul_xg`（条件选股）与 `formula_process_mul_exp`（专家公式）支持传入 `back_test=True` 开启日线多股票组合回测，回测结果在 `bt_result` 中返回。
[code] 
    # 批量调用选股公式
    def formula_process_mul_xg(formula_name: str = '',
                               formula_arg: str = '',
                               return_count: int = 1,
                               return_date: bool = False,
                               domain: int = -1,
                               data_source: int = 0,
                               stock_list: List[str] = [],
                               stock_period: str = '1d',
                               start_time: str = '',
                               end_time: str = '',
                               count: int = 0,
                               dividend_type: int = 0,
                               back_test: bool = False,
                               bt_config: dict = {})
    
    # 批量调用指标公式
    def formula_process_mul_zb(formula_name: str = '',
                               formula_arg: str = '',
                               xsflag: int = -1,
                               return_count: int = 1,
                               return_date: bool = False,
                               domain: int = -1,
                               data_source: int = 0,
                               stock_list: List[str] = [],
                               stock_period: str = '1d',
                               start_time: str = '',
                               end_time: str = '',
                               count: int = 0,
                               dividend_type: int = 0)
    
    # 批量调用专家公式
    def formula_process_mul_exp(formula_name: str = '',
                                formula_arg: str = '',
                                xsflag: int = -1,
                                return_count: int = 1,
                                return_date: bool = False,
                                domain: int = -1,
                                data_source: int = 0,
                                stock_list: List[str] = [],
                                stock_period: str = '1d',
                                start_time: str = '',
                                end_time: str = '',
                                count: int = 0,
                                dividend_type: int = 0,
                                back_test: bool = False,
                                bt_config: dict = {})
    
[/code]

####  输入参数

参数 | 是否必选 | 参数类型 | 参数说明  
---|---|---|---  
formula_name | Y | str | 公式名称  
formula_arg | Y | str | 公式参数  
xsflag | N | int | 数据精度，小于 0 返回默认精度，最大可返回 8 位小数；仅指标公式与专家公式有该参数  
return_count | N | int | 设置每个返回值的返回数，默认 1；填 0 返回全部  
return_date | N | bool | 设置是否返回日期，默认 False  
domain | N | int | 排序域，默认 -1；可选值见 `get_domain_sorthq`  
data_source | N | int | 数据源，0 沪深京（默认）、1 扩展行情  
stock_list | Y | List[str] | 股票代码列表  
stock_period | N | str | K线周期，默认 `1d`；本地模式支持到分钟线，服务端模式可到秒级与 `fst`、`auc`  
start_time | N | str | 起始时间  
end_time | N | str | 结束时间  
count | N | int | 截取K线数量，默认 0  
dividend_type | N | int | 复权类型 0不复权、1前复权、2后复权、3等比前复权、4等比后复权  
back_test | N | bool | 是否开启回测，默认 False；仅选股公式与专家公式支持  
bt_config | N | dict | 回测配置，默认 `{}`；只需传要调整的字段，省略即取默认值，基准默认 `999999.SH`  
  
  * domain和data_source仅在tdxaidata有效，tq无此入参，domain为-1时，stock_list最多可传入500只股票代码，否则不生效。
  * tqcenter模式下，需要先用盘后数据下载下载对应的数据
  * 选股公式只会返回结果中含有值为1的股票
  * tqcenter模式下，请注意一定要完整下载对应的盘后数据（或使用refresh_kline），以及return_count设置正确，保证结果都能返回。
  * 得到结果与客户端不一致通常是由于设置的K线数量不足导致。
  * dividend_type 的取值为：0不复权 1前复权 2后复权
  * count 为截取最新交易日开始往前的 n 条K线，当 count 参数不为 0 时，start_time 和 end_time 失效
  * count=-1 时，获取所有数据；
  * count=-2 时，使用无序列数据;开始日期、结束日期、返回数目都可以为空。返回一条无序列数据。相当于返回数据默认为数目为1，不用特别指定 return_count=1。
  * count=-1 时如果 return_count=0，返回结果的日期区间受 start_time 和 end_time 限制
  * 当 count 为 0 时，start_time 和 end_time 生效，指定K线为对应时间段内
  * count 最大值为 24000，count 为 -1 时为获取对应股票全部K线；日线以下周期最多支持 2400 个数据参与计算
  * 正常每个返回值的数据个数应该与 count 相同，但是 return_count 可以限制返回个数，去掉用不到的数据，以此提高能够返回的有效数据量；对于选股和多股指标排行场景，一般只需要返回最后一个数据进行判断股票是否选中或显示最后一个指标数据，return_count 为 1 就可以

> 回测场景下 return_count、return_date 只影响公式结果显示，不截断、不影响回测信号采集；需要看到完整信号序列时填 return_count=0。

####  回测配置bt_config

开启回测时传入，10 个字段，比例均为小数（`0.1` 表示 10%）。所有字段均可省略，只需传要调整的字段；`bt_config={}` 即全部取默认值，其中基准默认 `999999.SH`。

字段名 | 中文名 | 默认值 | 含义与约束  
---|---|---|---  
benchmark | 基准代码 | 999999.SH | 省略或传空字符串时取 `999999.SH`，同时决定回测的交易日时间轴  
initial_cash | 初始资金 | 1000000 | 非正数会纠正为默认值  
max_exposure | 最大总仓位 | 1 | 有效范围 (0, 1]，非正数或大于 1 纠正为 1；0 不代表禁止交易  
max_positions | 最大持仓数 | 10 | 小于 1 改为 1，大于 10 改为 10  
daily_entry_limit | 每日开仓上限 | 10 | 每日成功买入次数，显式传入时限制在 1 到 max_positions  
entry_weight_limit | 单股开仓仓位上限 | 0.1 | 开仓资金比例，不持续自动再平衡；显式传入时按总仓位和持仓数纠正  
max_holding_days | 最大持仓天数 | 选股 20、专家 -1 | 持仓天数超过该值触发卖出，非正数关闭  
stop_loss | 止损比例 | -1 | 正值且超过内部容差才启用，非正数关闭  
take_profit | 止盈比例 | -1 | 正值且超过内部容差才启用，非正数关闭  
trailing_stop | 移动止盈回撤 | -1 | 收盘价相对持仓最高价回落的比例，非正数关闭  
  
**回测参数不设置表示接受默认参数，买入默认开仓总资金/10**

####  返回数据

未开启回测时，返回以证券代码为键的字典，另含 `ErrorId`：

数据字段 | 默认返回 | 数据类型 | 数据说明  
---|---|---|---  
<证券代码> | Y | dict | 该股公式输出，形如 `{"输出线名": [{"Date": ..., "Value": ...}]}`；return_date 为 False 时输出线值为列表  
ErrorId | Y | str | `"0"` 表示调用成功  
  
开启回测（back_test=True）后：

数据字段 | 默认返回 | 数据类型 | 数据说明  
---|---|---|---  
<证券代码> | Y | dict | 该股公式输出，形如 `{"输出线名": ["0","1",...]}`，是信号而非实际成交  
backtest_task_id | Y | str | 临时任务标识，不是历史结果查询编号  
bt_result | Y | dict | 组合级回测汇总，19 个字段见下表  
ErrorId | Y | str | `"0"` 表示调用完成，仍需检查 err_msg  
err_msg | N | list | 消息列表，区间截短等提示写在这里  
Error | N | str | 仅在失败时出现  
  
bt_result 19 个字段**全部为字符串** ，日期格式 `YYYYMMDD`，金额、百分比、平均天数保留两位小数，计数为整数字符串；`_pct` 字段的 `"5.76"` 表示 5.76%，不是 0.0576。

字段名 | 中文名  
---|---  
initial_cash | 初始资金  
start_date | 实际开始日期  
end_date | 实际结束日期  
closed_trades | 已平仓轮次  
winning_trades | 盈利轮次  
win_rate_pct | 交易胜率  
trading_days | 交易日数  
profitable_days | 盈利天数  
profitable_days_pct | 盈利日占比  
max_drawdown_pct | 最大回撤率  
total_pnl | 最终净收益  
total_return_pct | 累计收益率  
benchmark_return_pct | 基准累计收益率  
peak_pnl | 最大收益金额  
peak_return_pct | 最高总收益率  
bench_annual_pct | 基准年化收益率  
annual_return_pct | 策略年化收益率  
avg_holding_days | 平均持仓天数  
avg_peak_days | 平均峰值日序  
  
####  回测说明

回测为**组合级** ，整个股票池共用一份初始资金和持仓限制，不是每只股票各分一份。

功能 | 当前支持情况  
---|---  
条件选股公式 | 支持，第一条输出线为买入信号  
专家公式 | 支持 ENTERLONG 买入、EXITLONG 卖出  
普通指标公式 | 不支持开启回测  
数据周期 | 仅日线 1d  
交易市场 | 成交入口仅沪、深、北；主要面向股票，非完整多品种仿真  
期货、期权、港美股 | 不支持回测交易  
做空、杠杆、同股加仓 | 不支持  
卖出 | 正常路径卖出全部可卖数量，不能指定比例或股数  
ETF、基金、债券 | 不视为完整支持，各品种交易制度未完整模拟  
自定义费用、滑点、初始持仓 | 不支持  
交易明细、每日净值曲线 | 接口不返回  
  
外层约束

  * stock_period 只能是 `1d`
  * start_time、end_time 必填且开始早于结束；**回测最长区间1250 个自然日** ，超出会截短并在 err_msg 里留消息
  * count 只能是 `0`（按日期区间加载）或 `-1`（全量历史加载，只采集区间内信号）；区间前数据可供公式计算，没有单独的预热期配置
  * bt_config 可只传需要调整的字段，`{}` 即全部默认；benchmark 省略或留空时取 `999999.SH`
  * return_count、return_date 只影响公式结果显示，不截断、不影响回测采集；xsflag 不控制回测精度
  * domain、data_source 在 tqcenter 里是死参数，不要用它们决定回测股票池

交易模型

  * 信号值必须**等于 1.0** ，不是任意非零数都触发
  * 同股同日同时有买卖信号时卖出优先；同日按先卖后买，同方向按 `(收盘价-开盘价)/开盘价` 降序
  * 按信号当日收盘价模拟成交，不保证真实交易能以此价成交；不完整模拟涨跌停、排队、成交量约束、部分成交与次日开盘成交
  * 已持有股票不加仓；清仓记录在收盘删除，不要依赖当天卖出后立即重买
  * 至少有 10 根历史日线才允许买入
  * 科创板至少 200 股、北证 A 股至少 100 股，其余按 100 股向下取整
  * 持仓超期、止盈止损等自动退出检查先于当天公式信号
  * 最后一个回测交易日禁止买入并尝试清仓，取价失败等情况不能保证全部卖出

已知边界（结果用于模型评估，不等同于实盘可实现收益）

  * max_drawdown_pct 混用各股日内高低价与收盘现金/仓位，不能当作严格的账户净值最大回撤
  * peak_pnl、peak_return_pct 不是实际账户权益峰值，不表示历史上账户必然达到该收益
  * avg_peak_days 不是优化出的最佳持仓时长
  * 复权与公司行为处理存在混用风险，配股资金及股份同步处理尚不严谨
  * 停牌或缺失行情估值、基准对齐、成交失败和最终资金复核仍有待完善
  * ErrorId="0" 只表示接口调用完成，不证明所有模型假设或结果算法均准确

失败返回

场景 | 返回  
---|---  
back_test=True 但 count 不是 0/-1、缺起止日期、formula_type 不是 1/2、bt_config 不是 dict | `{"ErrorId": "9", "Error": "回测仅支持条件选股或专家公式, 必须提供完整日期区间且 count 为 0 或 -1"}`  
  
####  接口使用
[code] 
    from tqcenter import tq
    
    tq.initialize(__file__)
    
    # 批量调用UPN 选股公式
    mul_xg_res = tq.formula_process_mul_xg(
        formula_name='UPN',
        formula_arg='3',
        return_count=3,
        return_date=True,
        stock_list=['688318.SH','600519.SH','000001.SZ'],
        stock_period='1d',
        count=5,
        dividend_type=1)
    print(mul_xg_res)
    
    # 批量调用CYX 指标公式
    mul_zb_res = tq.formula_process_mul_zb(
        formula_name='CYX',
        formula_arg='12',
        return_count=3,
        return_date=True,
        stock_list=['688318.SH','600519.SH','000001.SZ'],
        stock_period='1d',
        count=5,
        dividend_type=1)
    print(mul_zb_res)
    
[/code]

开启回测（完整配置）
[code] 
    from tqcenter import tq
    
    tq.initialize(__file__)
    
    # 批量调用UPN 选股公式并回测
    bt_res = tq.formula_process_mul_xg(
        formula_name='UPN',
        formula_arg='3',
        return_count=0,
        return_date=False,
        stock_list=['688318.SH'],
        stock_period='1d',
        start_time='20250101',
        end_time='20260101',
        count=-1,
        dividend_type=0,
        back_test=True,
        bt_config={
            'benchmark': '999999.SH',
            'initial_cash': 1000000,
            'max_exposure': 1.0,
            'max_positions': 10,
            'daily_entry_limit': 10,
            'entry_weight_limit': 0.1,
            'max_holding_days': 20,
            'stop_loss': -1,
            'take_profit': -1,
            'trailing_stop': -1,
        })
    print(bt_res['bt_result'])
    
[/code]

开启回测（只调需要的字段，基准用默认 999999.SH）
[code] 
    bt_res = tq.formula_process_mul_xg(
        formula_name='UPN',
        formula_arg='3',
        return_count=0,
        stock_list=['688318.SH'],
        start_time='20250101',
        end_time='20260101',
        count=-1,
        back_test=True,
        bt_config={'max_positions': 5, 'stop_loss': 0.08})
    print(bt_res['bt_result'])
    
[/code]

####  数据样本

未开启回测
[code] 
    {'000001.SZ': {'UP3': [{'Date': '20260203', 'Value': '0'}, {'Date': '20260204', 'Value': '0'}, {'Date': '20260205', 'Value': '0'}]},
    '600519.SH': {'UP3': [{'Date': '20260203', 'Value': '0'}, {'Date': '20260204', 'Value': '1'}, {'Date': '20260205', 'Value': '1'}]},
    '688318.SH': {'UP3': [{'Date': '20260203', 'Value': '0'}, {'Date': '20260204', 'Value': '0'}, {'Date': '20260205', 'Value': '0'}]}, 'ErrorId': '0'}
    
    {'000001.SZ': {'NOTEXT1': [{'Date': '20260203', 'Value': '11.06'}, {'Date': '20260204', 'Value': '11.08'}, {'Date': '20260205', 'Value': '11.11'}], 'NOTEXT2': [{'Date': '20260203', 'Value': '10.85'}, {'Date': '20260204', 'Value': '10.91'}, {'Date': '20260205', 'Value': '10.96'}], 'OUTPUT1': ['全国性银行 深圳板块 跨境支付CIPS ']},
    '600519.SH': {'NOTEXT1': [{'Date': '20260203', 'Value': '1494.05'}, {'Date': '20260204', 'Value': '1529.53'}, {'Date': '20260205', 'Value': '1565.00'}], 'NOTEXT2': [{'Date': '20260203', 'Value': '1446.08'}, {'Date': '20260204', 'Value': '1480.54'}, {'Date': '20260205', 'Value': '1515.00'}], 'OUTPUT1': ['酿酒 贵州板块 通达信88 白酒概念 ']},
    '688318.SH': {'NOTEXT1': [{'Date': '20260203', 'Value': '136.60'}, {'Date': '20260204', 'Value': '135.30'}, {'Date': '20260205', 'Value': '134.00'}], 'NOTEXT2': [{'Date': '20260203', 'Value': '131.74'}, {'Date': '20260204', 'Value': '131.48'}, {'Date': '20260205', 'Value': '131.22'}], 'OUTPUT1': ['软件服务 深圳板块 腾讯概念 华为鸿蒙 国产软件 互联金融 人工智能 ']}, 'ErrorId': '0'}
    
[/code]

开启回测（只列前 20 个信号值，UP3 实际共 243 个，其中 20 个为 `"1"`；本次未传 benchmark，用的是默认 999999.SH）
[code] 
    {
      "688318.SH": {
        "UP3": ["0","0","0","0","0","0","0","0","0","0","0","0","0","1","0","0","0","0","0","0", "..."]
      },
      "backtest_task_id": "A271B483-7CDE-4049-8D28-1BA5645E9FE7",
      "bt_result": {
        "initial_cash": "1000000.00",
        "start_date": "20250102",
        "end_date": "20251231",
        "closed_trades": "9",
        "winning_trades": "5",
        "win_rate_pct": "55.56",
        "trading_days": "243",
        "profitable_days": "72",
        "profitable_days_pct": "29.63",
        "max_drawdown_pct": "5.40",
        "total_pnl": "57552.14",
        "total_return_pct": "5.76",
        "benchmark_return_pct": "18.41",
        "peak_pnl": "160268.17",
        "peak_return_pct": "16.03",
        "bench_annual_pct": "18.94",
        "annual_return_pct": "5.92",
        "avg_holding_days": "18.11",
        "avg_peak_days": "10.11"
      },
      "ErrorId": "0"
    }
    
[/code]
