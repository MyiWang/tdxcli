# 查全部/指定持仓字典 get_positions

> 来源: https://help.tdx.com.cn/quant/docs/markdown/mindoc-1hho7blr2j340/mindoc-1hib696p7b7gc/mindoc-1hib6kkioc08g.html
> 章节: 附录_Lambda平台函数

###  查全部/指定持仓字典 get_positions
[code] 
    get_positions(symbols=None, refresh=True)
    
[/code]

用途：

  * `get_positions(symbols=None, order_book_id=None, refresh=True)` 返回 `dict[str, Position]`；不传过滤条件时返回全部持仓。
