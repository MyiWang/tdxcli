# 设置主窗口股票set_mainwnd_gp

> 来源: https://help.tdx.com.cn/quant/docs/markdown/ctx.stock.md/mindoc-1hpsjogvs0jdk.html
> 章节: 02_通用函数

###  把通达信客户端主窗口切换到指定证券，成功后主窗口直接显示该证券的行情页面
[code] 
    set_mainwnd_gp(stock_code: str = "") -> Dict
    
[/code]

###  输入参数

参数 | 是否必选 | 参数类型 | 参数说明  
---|---|---|---  
stock_code | Y | str | 要显示的证券代码，须带市场后缀，如 688318.SH、000001.SZ  
  
###  返回数据

数据字段 | 默认返回 | 数据类型 | 数据说明  
---|---|---|---  
ErrorId | Y | str | 执行结果码，成功为 0  
Msg | Y | str | 结果描述，成功时为 打开指定股票页面成功  
run_id | Y | str | 本次连接的任务 ID  
  
> stock_code 必须带市场后缀；只传 6 位数字（如 600519）或传入不存在的代码（如 999999.XX）时，主窗口不做切换并按失败处理。  
>  传空串时不发起切换，失败原因为 参数缺少:stock_code。  
>  切换属于客户端界面操作，主窗口重绘有延迟，紧接着调用 `get_mainwnd_info` 可能仍读到切换前的状态，稍候再读即可。  
>  该接口只改变客户端主窗口的显示，不影响策略内任何取数结果。  
>  切换失败（代码无效、客户端未运行、连接异常）时返回空字典 `{}`。  
>  需要读取主窗口当前显示的证券时，用 `get_mainwnd_info()`。

###  接口使用

把客户端主窗口切换到科创板 688318.SH。
[code] 
    from tqcenter import tq
    tq.initialize(__file__)
    res = tq.set_mainwnd_gp(stock_code="688318.SH")
    print(res)
    
[/code]

###  数据样本
[code] 
    {
    "ErrorId": "0",
    "Msg": "打开指定股票页面成功",
    "run_id": "6"
    }
    
[/code]
