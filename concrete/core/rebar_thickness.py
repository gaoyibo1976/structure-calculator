import re
import math

# 极简变量名：n(根数), d(直径), c(保护层), dv(箍筋直径), sn(排间净距)
# At(总面积), xc(合力中心), rc(各排中心高度), π(圆周率)
π = math.pi


# ---------------------- 平法标注解析模块 ----------------------
def parse_flat(r_str):
    """
    解析平法标注，返回排配置列表（平法原始顺序，最多四排）
    
    :param r_str: 平法标注字符串
    :return: (排配置列表, 错误信息列表)
    """
    r = []
    errors = []
    
    if "/" in r_str and " " not in r_str:
        # 格式：2d22/2d25
        parts = r_str.split("/")[:4]
        
        # 检查1：从梁边算起的各排钢筋数量应大于等于下一排
        for i in range(len(parts) - 1):
            g_current = re.findall(r"(\d+)[a-zA-Z](\d+)", parts[i])
            g_next = re.findall(r"(\d+)[a-zA-Z](\d+)", parts[i+1])
            if g_current and g_next:
                n_current = int(g_current[0][0])
                n_next = int(g_next[0][0])
                if n_current < n_next:
                    errors.append(f"FLAT_ERR_001: 从梁边算起的第{i+1}排钢筋数量{n_current}应大于等于下一排{n_next}")
        
        for s in parts:
            # 支持任意英文字母作为分隔符，不区分大小写
            g = re.findall(r"(\d+)[a-zA-Z](\d+)", s)
            if g:
                n, d = int(g[0][0]), int(g[0][1])
                r.append((n, d))
        
        # 检查2：钢筋总数量与各排数量之和不一致
        g_total = re.findall(r"(\d+)[a-zA-Z](\d+)", r_str)
        if g_total:
            total_n = sum(int(g[0][0]) for g in g_total)
            sum_n = sum(n for n, d in r)
            if total_n != sum_n:
                errors.append(f"FLAT_ERR_002: 钢筋总数量{total_n}与各排数量之和{sum_n}不一致")
                
    elif " " in r_str:
        # 格式：2d22 2/4
        s1, s2 = r_str.strip().split(maxsplit=1)
        # 支持任意英文字母作为分隔符，不区分大小写
        g = re.findall(r"(\d+)[a-zA-Z](\d+)", s1)
        if g:
            tn, d = int(g[0][0]), int(g[0][1])
            for n in list(map(int, s2.split("/")))[:4]:
                r.append((n, d))
                
            # 检查1：从梁边算起的各排钢筋数量应大于等于下一排
            parts = s2.split("/")
            for i in range(len(parts) - 1):
                if i + 1 < len(parts):
                    n_current = int(parts[i])
                    n_next = int(parts[i+1])
                    if n_current < n_next:
                        errors.append(f"FLAT_ERR_001: 从梁边算起的第{i+2}排钢筋数量{n_current}应大于等于下一排{n_next}")
            
            # 检查2：钢筋总数量与各排数量之和不一致
            g_total = re.findall(r"(\d+)[a-zA-Z](\d+)", r_str)
            if g_total:
                total_n = sum(int(g[0][0]) for g in g_total)
                sum_n = sum(n for n, d in r)
                if total_n != sum_n:
                    errors.append(f"FLAT_ERR_002: 钢筋总数量{total_n}与各排数量之和{sum_n}不一致")
    else:
        # 格式：2d22
        # 支持任意英文字母作为分隔符，不区分大小写
        g = re.findall(r"(\d+)[a-zA-Z](\d+)", r_str)
        if g:
            tn = sum(int(n) for n, d in g)
            md = max(int(d) for n, d in g)
            r.append((tn, md))
            
            # 检查2：钢筋总数量与各排数量之和不一致
            total_n = sum(int(g[0][0]) for g in g)
            sum_n = sum(n for n, d in r)
            if total_n != sum_n:
                errors.append(f"FLAT_ERR_002: 钢筋总数量{total_n}与各排数量之和{sum_n}不一致")
    
    return r[:4], errors


# ---------------------- 核心计算模块（左远右近逻辑） ----------------------
def calc_core(r_str, c, dv, sn, isbottom):
    """
    核心计算模块（梁底标注左远右近；梁顶反序后也为左远右近）
    :param r_str: 平法标注字符串
    :param c: 保护层厚度
    :param dv: 箍筋直径
    :param sn: 排间净距
    :param isbottom: 是否为梁底（True=梁底，False=梁顶）
    :return: (as值, 错误信息列表)
    """
    # 解析平法标注
    r, errors = parse_flat(r_str)

    k = len(r)
    area_list = []

    for i in range(k):
        n, d = r[i]
        area = n * π * (d / 2) ** 2
        area_list.append(area)
    At = sum([n * π * (d / 2) ** 2 for n, d in r])

    # 根据isbottom参数决定是否反转排序列表
    if isbottom:
        r_calc = r #是梁底截面，不用反序
    else:
        r_calc = r[::-1] #是梁顶截面，需要把钢筋和面积列表都反序
        area_list.reverse()

    n1, d1 = r_calc[0] if k >= 1 else (0, 0)
    n2, d2 = r_calc[1] if k >= 2 else (0, 0)
    n3, d3 = r_calc[2] if k >= 3 else (0, 0)
    n4, d4 = r_calc[3] if k >= 4 else (0, 0)

    # 逐排计算中心高度：从靠近梁边（第1排）到最远（第k排）
    rc_list = [0.0] * k
    height_calc = []
    if k >= 1:
        rc_list[0] = c + dv + d1 / 2
    if k >= 2:
        rc_list[1] = rc_list[0] + d1 / 2 + sn + d2 / 2
    if k >= 3:
        rc_list[2] = rc_list[1] + d2 / 2 + sn + d3 / 2
    if k >= 4:
        rc_list[3] = rc_list[2] + d3 / 2 + sn + d4 / 2

    # 计算面积：按原始标注顺序（左远右近）

    xc = sum(area_list[i] * rc_list[i] for i in range(k)) / At
    
    # 返回as值：第一排钢筋的中心高度（最靠近梁边的排）
    return (round(At,2),round(xc,2), errors)
