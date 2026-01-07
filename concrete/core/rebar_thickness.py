import re
import math

# 极简变量名：n(根数), d(直径), c(保护层), dv(箍筋直径), sn(排间净距)
# At(总面积), xc(合力中心), rc(各排中心高度), π(圆周率)
π = math.pi


# ---------------------- 平法标注解析模块 ----------------------
def parse_flat(r_str):
    """解析平法标注，返回排配置列表（平法原始顺序，最多四排）"""
    r = []
    if "/" in r_str and " " not in r_str:
        for s in r_str.split("/")[:4]:
            g = re.findall(r"(\d+)d(\d+)", s)
            if g:
                n, d = int(g[0][0]), int(g[0][1])
                r.append((n, d))
    elif " " in r_str:
        s1, s2 = r_str.strip().split(maxsplit=1)
        g = re.findall(r"(\d+)d(\d+)", s1)
        if g:
            tn, d = int(g[0][0]), int(g[0][1])
            for n in list(map(int, s2.split("/")))[:4]:
                r.append((n, d))
    else:
        g = re.findall(r"(\d+)d(\d+)", r_str)
        if g:
            tn = sum(int(n) for n, d in g)
            md = max(int(d) for n, d in g)
            r.append((tn, md))
    return r[:4]


# ---------------------- 核心计算模块（左远右近逻辑） ----------------------
def calc_core(r, c=20, dv=10, sn=25, isbottom=True):
    """
    核心计算模块（梁底标注左远右近；梁顶反序后也为左远右近）
    :param r: 排配置列表（parse_flat输出）
    :param c: 保护层厚度
    :param dv: 箍筋直径
    :param sn: 排间净距
    :param isbottom: 是否为梁底（True=梁底，False=梁顶）
    :return: 计算结果字典
    """
    k = len(r)
    # 根据isbottom参数决定是否反转排序列表
    if isbottom:
        # 梁底：左远右近转为计算用的左近右远（方便从靠近梁边开始计算高度）
        r_calc = r[::-1]
    else:
        # 梁顶：不需要反转，直接使用原始顺序
        r_calc = r
    n1, d1 = r_calc[0] if k >= 1 else (0, 0)
    n2, d2 = r_calc[1] if k >= 2 else (0, 0)
    n3, d3 = r_calc[2] if k >= 3 else (0, 0)
    n4, d4 = r_calc[3] if k >= 4 else (0, 0)

    # 精度控制：面积1位，距离2位
    prec_A = 1
    prec_x = 2

    # 逐排计算中心高度：从靠近梁边（第1排）到最远（第k排）
    rc_list = [0.0] * k
    height_calc = []
    if k >= 1:
        rc_list[0] = c + dv + d1 / 2
        height_calc.append(f"距离梁边第1排（靠近梁边）：c + dv + d/2 = {c} + {dv} + {d1}/2 = {rc_list[0]:.2f}mm")
    if k >= 2:
        rc_list[1] = rc_list[0] + d1 / 2 + sn + d2 / 2
        height_calc.append(
            f"距离梁边第2排：距离梁边第1排中心 + d1/2 + sn + d2/2 = {rc_list[0]:.2f} + {d1}/2 + {sn} + {d2}/2 = {rc_list[1]:.2f}mm")
    if k >= 3:
        rc_list[2] = rc_list[1] + d2 / 2 + sn + d3 / 2
        height_calc.append(
            f"距离梁边第3排：距离梁边第2排中心 + d2/2 + sn + d3/2 = {rc_list[1]:.2f} + {d2}/2 + {sn} + {d3}/2 = {rc_list[2]:.2f}mm")
    if k >= 4:
        rc_list[3] = rc_list[2] + d3 / 2 + sn + d4 / 2
        height_calc.append(
            f"距离梁边第4排（最远）：距离梁边第3排中心 + d3/2 + sn + d4/2 = {rc_list[2]:.2f} + {d3}/2 + {sn} + {d4}/2 = {rc_list[3]:.2f}mm")

    # 计算面积：按原始标注顺序（左远右近）
    area_list = []
    for i in range(k):
        n, d = r[i]
        area = n * π * (d / 2) ** 2
        area_list.append(round(area, prec_A))
    At = sum([n * π * (d / 2) ** 2 for n, d in r])
    At_fmt = round(At, prec_A)

    # 合力中心计算：按原始标注顺序的面积和对应高度加权平均
    # 反转高度列表：匹配原始标注的左远右近顺序（r[0]对应最远，高度最大）
    rc_list_original = rc_list[::-1]
    xc = sum(area_list[i] * rc_list_original[i] for i in range(k)) / At
    xc_fmt = round(xc, prec_x)

    # 整理输出用的面积格式（按原始标注顺序）
    A_fmt = {}
    for i in range(k):
        A_fmt[f"A{i + 1}_fmt"] = area_list[i]

    # 返回结果：包含原始标注顺序的高度、面积
    return {
        "r": r,
        "k": k,
        "c": c,
        "dv": dv,
        "sn": sn,
        "rc_list": rc_list_original,  # 原始标注顺序（左远右近）的高度列表
        "At_fmt": At_fmt,
        "xc_fmt": xc_fmt,
        "height_calc": height_calc,
        **A_fmt
    }

