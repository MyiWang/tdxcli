# 查单只持仓 get_position

> 来源: https://help.tdx.com.cn/quant/docs/markdown/mindoc-1hho7blr2j340/mindoc-1hib696p7b7gc/mindoc-1hib6nhrouuvg.html
> 章节: 附录_Lambda平台函数

###  查单只持仓 get_position
[code] 
    get_position(symbol, refresh=True)
    
[/code]

用途：

  * `get_position(symbol=None, order_book_id=None, refresh=True)` 返回单只证券 `Position`；无持仓返回 `None`；未传代码会报错。
