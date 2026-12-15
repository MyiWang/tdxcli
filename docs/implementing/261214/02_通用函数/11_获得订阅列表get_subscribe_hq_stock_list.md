# 获得订阅列表get_subscribe_hq_stock_list

> 来源: https://help.tdx.com.cn/quant/docs/markdown/ctx.stock.md/mindoc-1h1137r4k2mas.html
> 章节: 02_通用函数

###  获得当前策略订阅的股票列表
[code] 
    get_subscribe_hq_stock_list():
    
[/code]

###  接口使用
[code] 
    from tqcenter import tq
    
    tq.initialize(__file__)
    
    sub_list = tq.get_subscribe_hq_stock_list()
    print(sub_list)
    
[/code]

###  数据样本
[code] 
    ['600519.SH']
    
[/code]
