# 获取自定义板块列表get_user_sector

> 来源: https://help.tdx.com.cn/quant/docs/markdown/mindoc-1h139a4ckchkk/mindoc-1h1hauh9inaac.html
> 章节: 06_自选股自定义板块

###  获取自定义板块代码列表
[code] 
    get_user_sector(block_bond) -> List:
    
[/code]

###  输入参数

参数 | 是否必选 | 参数类型 | 参数说明  
---|---|---|---  
block_bond | N | int | 0:股票 1:债券 2:主体 缺省为0  
  
###  接口使用
[code] 
    from tqcenter import tq
    tq.initialize(__file__)
    user_list = tq.get_user_sector()
    print(user_list)
    print(len(user_list))
    
[/code]

###  数据样本
[code] 
    [{'Code': 'CSBK', 'Name': '测试板块'}, {'Code': 'CSBK2', 'Name': '测试板块2'}]
    
[/code]
