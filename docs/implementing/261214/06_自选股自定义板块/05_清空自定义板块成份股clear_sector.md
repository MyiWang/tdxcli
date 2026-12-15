# 清空自定义板块成份股clear_sector

> 来源: https://help.tdx.com.cn/quant/docs/markdown/mindoc-1h139a4ckchkk/mindoc-1h10sbcnl1c94.html
> 章节: 06_自选股自定义板块

###  清空指定通达信客户端自定义板块的成份股
[code] 
    clear_sector(block_code:str = '', block_bond: int = 0):
    
[/code]

###  输入参数

参数 | 是否必选 | 参数类型 | 参数说明  
---|---|---|---  
block_code | Y | str | 自定义板块简称  
block_bond | N | int | 0:股票 1:债券 2:主体 缺省为0  
  
###  接口使用
[code] 
    from tqcenter import tq
    tq.initialize(__file__)
    clear_ptr = tq.clear_sector(block_code='CSBK')
    print(clear_ptr)
    
[/code]

###  数据样本
[code] 
    {
       "Error" : "清空CSBK板块成功",
       "ErrorId" : "0",
       "run_id" : "1"
    }
    
[/code]
