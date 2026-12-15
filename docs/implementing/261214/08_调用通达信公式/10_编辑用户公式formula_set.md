# 编辑用户公式formula_set

> 来源: https://help.tdx.com.cn/quant/docs/markdown/mindoc-1h3hrvkp4sc0g/mindoc-1hqp98ot4nej0.html
> 章节: 08_调用通达信公式

###  把公式源码写入通达信客户端的公式管理器，可指定公式类型与公式名称，也可删除已有公式
[code] 
    formula_set(formula_src: str = "",
                formula_name: str = "",
                formula_type: int = 0,
    			draw_type: int = 0,
                del_flag: int = 0,
                at_once: int = 0
    ) -> dict
    
[/code]

###  输入参数

参数 | 是否必选 | 参数类型 | 参数说明  
---|---|---|---  
formula_src | N | str | 公式源码，如 `UP3:UPNDAY(CLOSE,3);`，长度不超过 10K  
formula_name | Y | str | 公式英文简称，如 `UPN2`，不能为空且不超过 13 个字符  
formula_type | N | int | 公式类型，`0` 技术指标公式、`1` 条件选股公式、`2` 专家系统公式、`3` 五彩K线公式，默认 `0`  
draw_type | N | int | `0` 默认（无），`1` 主图指标，`2` 副图叠加K线的指标，`11` 强制不使用复权，`12` 无序列数据  
del_flag | N | int | `0` 写入公式（同名公式会被覆盖）、`1` 删除公式，默认 `0`  
at_once | N | int | 是否立即执行此公式，`0` 否、`1` 是，默认 `0`  
  
###  接口使用

向客户端写入一个条件选股公式 `UPN2`，源码为 `UP3:UPNDAY(CLOSE,3);`。
[code] 
    from tqcenter import tq
    
    tq.initialize(__file__)
    
    fs = tq.formula_set(
    formula_src="UP3:UPNDAY(CLOSE,3);",
    formula_name="UPN2",
    formula_type=1,
    )
    print(fs)
    
[/code]

###  数据样本
[code] 
    {
    "ErrorId": "0",
    "Msg": "设置公式成功。",
    "run_id": "2"
    }
    
[/code]
