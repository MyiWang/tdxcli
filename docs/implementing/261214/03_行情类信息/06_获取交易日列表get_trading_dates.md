# 获取交易日列表get_trading_dates

> 来源: https://help.tdx.com.cn/quant/docs/markdown/mindoc-1ctuhthaq5qmg/mindoc-1h10q7i3702rk.html
> 章节: 03_行情类信息

###  根据指定时间段获取交易日列表
[code] 
    get_trading_dates(market: str,
    				start_time: str,
    				end_time: str,
    				count:int = -1) -> List:
    
[/code]

###  输入参数

参数 | 是否必选 | 参数类型 | 参数说明  
---|---|---|---  
market | Y | str | 市场代码（暂固定为SH）  
start_time | N | str | 起始日期  
end_time | N | str | 结束日期  
count | N | int | 返回最近的count个交易日  
  
  * 需要先在客户端下载上证指数（999999）的盘后数据 目前仅支持A股
  * count > 0时，限制返回从结束日期往前最近的count个在限定时间段中的交易日

###  接口使用
[code] 
    from tqcenter import tq
    
    tq.initialize(__file__)
    
    trade_dates = tq.get_trading_dates(market = 'SH', start_time = '20220101', end_time = '', count = 10);
    print(trade_dates)
    
[/code]

###  数据样本
[code] 
    ['20251211', '20251212', '20251215', '20251216', '20251217', '20251218', '20251219', '20251222', '20251223', '20251224']
    
[/code]
