# -*- coding: utf-8 -*-
"""
钢筋as自动计算模块
"""
import re
import math

π = math.pi

def parse_flat_and_calc_as(area_str):
    """
    解析平法标注并自动计算as
    :param area_str: 钢筋面积标注字符串，如"4d20"、"4d20/4d25"或"9d25 3/3/5"
    :return: dict - {"as": 计算的as值, "is_flat": 是否为平法标注, "area": 钢筋面积}
    """
    # 判断是否为平法标注
    is_flat = False
    
    # 检查单排标注（如"4d20"）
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
        r = []
        
        if "/" in area_str and " " not in area_str:
            # 斜杠分隔多排
            for s in area_str.split("/")[:4]:
                g = re.findall(r"(\d+)d(\d+)", s)
                if g:
                    n, d = int(g[0][0]), int(g[0][1])
                    r.append((n, d))
        elif " " in area_str:
            # 空格分隔多排
            parts = area_str.strip().split(maxsplit=1)
            s1, s2 = parts[0], parts[1]
            
            g = re.findall(r"(\d+)d(\d+)", s1)
            if g:
                tn, d = int(g[0][0]), int(g[0][1])
                r.append((tn, d))
            
            for n in list(map(int, s2.split("/")))[:4]:
                r.append((n, 0))
        else:
            # 单排标注（如"4d20"）
            g = re.findall(r"(\d+)d(\d+)", area_str)
            if g:
                n, d = int(g[0][0]), int(g[0][1])
                r.append((n, d))
        
        if len(r) == 0:
            return {"as": 42.5, "is_flat": False, "area": 0.0}
        
        # 计算as（保护层厚度）
        k = len(r)
        
        # 计算各排中心高度
        rc_list = [0.0] * k
        c = 20  # 保护层厚度
        dv = 10  # 箍筋直径
        sn = 25  # 排间净距
        
        if k >= 1:
            rc_list[0] = c + dv + r[0][1] / 2
        if k >= 2:
            rc_list[1] = rc_list[0] + r[0][1] / 2 + sn + r[1][1] / 2
        if k >= 3:
            rc_list[2] = rc_list[1] + r[1][1] / 2 + sn + r[2][1] / 2
        if k >= 4:
            rc_list[3] = rc_list[2] + r[2][1] / 2 + sn + r[3][1] / 2
        
        # 计算面积
        area_list = []
        for i in range(k):
            n, d = r[i]
            area = n * π * (d / 2) ** 2
            area_list.append(round(area, 1))
        
        At = sum(area_list)
        
        # 计算合力中心
        xc = sum(area_list[i] * rc_list[i] for i in range(k)) / At
        
        as_value = round(rc_list[0], 1)
        
        return {
            "as": as_value,
            "is_flat": is_flat,
            "area": At
        }
    
    else:
        # 不是平法标注，返回默认值
        return {
            "as": 42.5,
            "is_flat": False,
            "area": 0.0
        }
