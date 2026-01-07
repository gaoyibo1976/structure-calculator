# -*- coding: utf-8 -*-
"""
钢筋as自动计算模块
"""
from concrete.core.rebar_thickness import parse_flat, reverse_top_rebar, calc_core

def parse_flat_and_calc_as(area_str, rebar_pos="bottom"):
    """
    解析平法标注并自动计算as
    :param area_str: 钢筋面积标注字符串，如"4d20"、"4d20/4d25"或"9d25 3/3/5"
    :param rebar_pos: 钢筋位置，"top"表示梁顶，"bottom"表示梁底
    :return: dict - {"as": 计算的as值, "is_flat": 是否为平法标注, "area": 钢筋面积}
    """
    # 判断是否为平法标注
    is_flat = False
    
    # 检查单排标注（如"4d20"）
    import re
    g = re.findall(r"(\d+)d(\d+)", area_str)
    if g and "/" not in area_str and " " not in area_str:
        is_flat = True
    
    # 检查斜杠分隔的多排标注
    elif "/" in area_str and " " not in area_str:
        is_flat = True
    
    # 检查空格分隔的多排标注
    elif " " in area_str:
        is_flat = True
    
    if is_flat:
        # 解析平法标注
        r = parse_flat(area_str)
        
        if len(r) == 0:
            return {"as": 42.5, "is_flat": False, "area": 0.0}
        
        # 根据钢筋位置决定是否反转顺序
        if rebar_pos == "top":
            r_calc = reverse_top_rebar(r)
        else:
            r_calc = r
        
        # 计算as（保护层厚度）
        res = calc_core(r_calc, c=20, dv=10, sn=25)
        
        # 获取第一排钢筋的中心高度（最靠近梁边的排）
        # 注意：rc_list是原始标注顺序（左远右近），所以最后一排是最靠近梁边的
        as_value = round(res['rc_list'][-1], 1)
        
        return {
            "as": as_value,
            "is_flat": is_flat,
            "area": res['At_fmt']
        }
    
    else:
        # 不是平法标注，返回默认值
        return {
            "as": 42.5,
            "is_flat": False,
            "area": 0.0
        }
