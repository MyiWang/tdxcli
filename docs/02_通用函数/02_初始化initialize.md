# 初始化initialize

> 来源: https://help.tdx.com.cn/quant/docs/markdown/ctx.stock.md/mindoc-1cv85e8u9nb0c.html
> 章节: 02_通用函数

[code]
    initialize(__file__) #所有策略连接通达信客户端都必须调用此函数进行初始化
    
[/code]

###  调用方法:
[code] 
    from tqcenter import tq
    
    tq.initialize(__file__)
    
[/code]

###  注意事项:

1.tqcenter本地客户端模式下，使用tq前需要调用这个函数进行初始化。  
2.同一个py文件，不能initialize多次。同一个位置的有initialize的py文件也不能同时运行，第二次执行initialize会提示错误。
