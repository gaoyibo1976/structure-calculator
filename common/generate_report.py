#!/usr/bin/env python3
"""
荷载组合计算书生成脚本
独立运行，导入 LoadCombination 类并输出所有组合结果。
"""

import sys
import os
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.load_combination import LoadCombination


def print_combinations_2012(lc: LoadCombination, output_file: str = "荷载组合计算书_2012.txt") -> None:
    """打印2012版本所有组合的计算结果，并输出到文本文件"""
    import sys
    from datetime import datetime

    # 获取当前脚本所在的目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # 构建输出文件的完整路径
    output_path = os.path.join(script_dir, output_file)

    class Tee:
        def __init__(self, filename):
            self.terminal = sys.stdout
            self.log = open(filename, 'w', encoding='utf-8')
        
        def write(self, message):
            self.terminal.write(message)
            self.log.write(message)
        
        def flush(self):
            self.terminal.flush()
            self.log.flush()
        
        def close(self):
            self.log.close()

    tee = Tee(output_path)
    sys.stdout = tee

    print("=" * 85)
    print("                    荷 载 组 合 计 算 书 (2012版)")
    print("=" * 85)
    
    # 打印生成时间
    current_time = datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")
    print(f"\n生成时间: {current_time}")
    
    # 打印输入参数
    print("\n" + "=" * 85)
    print("【一】输入参数")
    print("=" * 85)
    
    print("\n【1.1】荷载效应值")
    print("-" * 60)
    print(f"  永久荷载 (D)      : {lc.loads['D']:>10.2f}")
    print(f"  楼面活荷载 (L)    : {lc.loads['L']:>10.2f}")
    print(f"  雪荷载 (S)        : {lc.loads['S']:>10.2f}")
    print(f"  正风压 (W+)       : {lc.loads['Wp']:>10.2f}")
    print(f"  负风压 (W-)       : {lc.loads['Wn']:>10.2f}")
    print(f"  屋面积灰荷载 (Du)  : {lc.loads['Du']:>10.2f}")
    print(f"  检修荷载 (Mtn)    : {lc.loads['Mtn']:>10.2f}")
    print(f"  水浮力荷载 (Fl)   : {lc.loads['Fl']:>10.2f}")
    print(f"  人防荷载 (Rf)     : {lc.loads['Rf']:>10.2f}")
    
    print("\n【1.2】组合值系数 (ψ_c)")
    print("-" * 60)
    print(f"  活载组合值系数 (ψ_c_L)    : {lc.psi_c['L']:>10.2f}")
    print(f"  雪载组合值系数 (ψ_c_S)    : {lc.psi_c['S']:>10.2f}")
    print(f"  风载组合值系数 (ψ_c_W)    : {lc.psi_c['W']:>10.2f}")
    print(f"  积灰荷载组合值系数 (ψ_c_Du) : {lc.psi_c['Du']:>10.2f}")
    
    print("\n【1.3】准永久值系数 (ψ_q)")
    print("-" * 60)
    print(f"  活载准永久值系数 (ψ_q_L)  : {lc.psi_q['L']:>10.2f}")
    print(f"  雪载准永久值系数 (ψ_q_S)  : {lc.psi_q['S']:>10.2f}")
    print(f"  积灰荷载准永久值系数 (ψ_q_Du): {lc.psi_q['Du']:>10.2f}")
    
    print("\n【1.4】分项系数 (γ)")
    print("-" * 60)
    print(f"  恒载控制时分项系数 (γ_G)  :      1.35")
    print(f"  可变荷载控制时分项系数 (γ_G)  :    1.20")
    print(f"  恒载有利时分项系数 (γ_G)  :      1.00")
    print(f"  可变荷载分项系数 (γ_Q)    :      1.40")
    print(f"  水浮力分项系数 (γ_Fl)   : {lc.gamma_Fl:>10.2f}")
    print(f"  人防荷载分项系数 (γ_Rf)   : {lc.gamma_Rf:>10.2f}")
    print(f"  结构重要性系数 (γ_S)     : {lc.gamma_S:>10.2f}")
    
    print("\n【1.5】其他配置")
    print("-" * 60)
    combine_LS_str = "是" if lc.combine_LS else "否"
    print(f"  同时考虑活载与雪载        : {combine_LS_str:>10}")
    
    # 打印规范依据
    print("\n" + "=" * 85)
    print("【二】规范依据")
    print("=" * 85)
    print("\n  1. GB 50068-2012 《建筑结构可靠性设计统一标准》")
    print("  2. GB 50009-2012 《建筑结构荷载规范》")
    print("  3. GB 51249-2017 《建筑钢结构防火技术规范》")
    
    # 基本组合
    print("\n" + "=" * 85)
    print("【三】基本组合（承载能力极限状态）")
    print("=" * 85)
    print("\n  计算公式（GB 50068-2012）：")
    print("    当永久荷载起控制作用时（不利）：")
    print("      S = 1.35×S_G + 1.4×Σ(ψ_ci×S_Qi)")
    print("    当可变荷载起控制作用时（不利）：")
    print("      S = 1.2×S_G + 1.4×S_Q1 + 1.4×Σ(ψ_ci×S_Qi)")
    print("    当永久荷载有利时：")
    print("      S = 1.0×S_G + 1.4×S_Q1 + 1.4×Σ(ψ_ci×S_Qi)")
    print("-" * 60)
    
    basic = lc.basic_2012()
    print(f"\n  共 {len(basic['list'])} 个组合")
    
    # 分类显示组合
    normal_items = []
    fl_items = []
    mtn_items = []
    rf_items = []
    for item in basic['list']:
        if 'Mtn' in item['expr']:
            mtn_items.append(item)
        elif 'Rf' in item['expr']:
            rf_items.append(item)
        elif 'Fl' in item['expr']:
            fl_items.append(item)
        else:
            normal_items.append(item)
    
    # 用于存储各分组的极值，用于结果总结
    basic_group_max = {}
    basic_group_min = {}
    
    # 打印普通组合
    if normal_items:
        max_g = max(normal_items, key=lambda x: x["val"])
        min_g = min(normal_items, key=lambda x: x["val"])
        basic_group_max['普通'] = max_g
        basic_group_min['普通'] = min_g
        print("\n  【普通组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(normal_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印水浮力组合（如果水浮力不为0）
    if fl_items and lc.loads['Fl'] != 0:
        max_g = max(fl_items, key=lambda x: x["val"])
        min_g = min(fl_items, key=lambda x: x["val"])
        basic_group_max['水浮力'] = max_g
        basic_group_min['水浮力'] = min_g
        print("\n  【水浮力组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(fl_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印检修荷载组合（如果检修荷载不为0）
    if mtn_items and lc.loads['Mtn'] != 0:
        max_g = max(mtn_items, key=lambda x: x["val"])
        min_g = min(mtn_items, key=lambda x: x["val"])
        basic_group_max['检修'] = max_g
        basic_group_min['检修'] = min_g
        print("\n  【检修荷载组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(mtn_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印人防荷载组合（如果人防荷载不为0）
    if rf_items and lc.loads['Rf'] != 0:
        max_g = max(rf_items, key=lambda x: x["val"])
        min_g = min(rf_items, key=lambda x: x["val"])
        basic_group_max['人防'] = max_g
        basic_group_min['人防'] = min_g
        print("\n  【人防荷载组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(rf_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 标准组合
    print("\n" + "=" * 85)
    print("【四】标准组合（正常使用极限状态）")
    print("=" * 85)
    print("\n  计算公式（GB 50068-2012）：")
    print("    S = S_Gk + S_Q1k + Σ(ψ_ci × S_Qik)")
    print("    其中：")
    print("      所有荷载分项系数均为 1.0")
    print("-" * 60)
    
    std = lc.standard()
    print(f"\n  共 {len(std['list'])} 个组合")
    
    # 分类显示组合
    normal_items_std = []
    fl_items_std = []
    mtn_items_std = []
    for item in std['list']:
        if 'Mtn' in item['expr']:
            mtn_items_std.append(item)
        elif 'Fl' in item['expr']:
            fl_items_std.append(item)
        else:
            normal_items_std.append(item)
    
    # 用于存储各分组的极值，用于结果总结
    std_group_max = {}
    std_group_min = {}
    
    # 打印普通组合
    if normal_items_std:
        max_g = max(normal_items_std, key=lambda x: x["val"])
        min_g = min(normal_items_std, key=lambda x: x["val"])
        std_group_max['普通'] = max_g
        std_group_min['普通'] = min_g
        print("\n  【普通组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(normal_items_std, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印水浮力组合（如果水浮力不为0）
    if fl_items_std and lc.loads['Fl'] != 0:
        max_g = max(fl_items_std, key=lambda x: x["val"])
        min_g = min(fl_items_std, key=lambda x: x["val"])
        std_group_max['水浮力'] = max_g
        std_group_min['水浮力'] = min_g
        print("\n  【水浮力组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(fl_items_std, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印检修荷载组合（如果检修荷载不为0）
    if mtn_items_std and lc.loads['Mtn'] != 0:
        max_g = max(mtn_items_std, key=lambda x: x["val"])
        min_g = min(mtn_items_std, key=lambda x: x["val"])
        std_group_max['检修'] = max_g
        std_group_min['检修'] = min_g
        print("\n  【检修荷载组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(mtn_items_std, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 准永久组合
    print("\n" + "=" * 85)
    print("【五】准永久组合（正常使用极限状态）")
    print("=" * 85)
    print("\n  计算公式（GB 50068-2012）：")
    print("    S = S_Gk + Σ(ψ_qi × S_Qik)")
    print("    其中：")
    print("      ψ_qi 为准永久值系数")
    print("-" * 60)
    
    perm = lc.quasi_permanent()
    print(f"\n  共 {len(perm['list'])} 个组合")
    
    perm_group_max = None
    perm_group_min = None
    
    if perm['list']:
        perm_group_max = max(perm['list'], key=lambda x: x["val"])
        perm_group_min = min(perm['list'], key=lambda x: x["val"])
    
    print("-" * 85)
    print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
    print("-" * 85)
    for idx, item in enumerate(perm['list'], 1):
        mark = ""
        if perm_group_max and item['val'] == perm_group_max['val']:
            mark = "  ★最大值"
        elif perm_group_min and item['val'] == perm_group_min['val']:
            mark = "  ☆最小值"
        id_str = f"{idx:<3d}"
        print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
    print("-" * 85)
    
    # 抗火组合
    print("\n" + "=" * 85)
    print("【六】抗火组合（偶然组合）")
    print("=" * 85)
    print("\n  计算公式（GB 51249-2017 式 4.1.3-1）：")
    print("    S = 1.0 × S_G + 0.5 × S_L")
    print("-" * 60)
    
    fire = lc.fire_combination()
    print(f"\n  共 {len(fire['list'])} 个组合")
    print("-" * 85)
    print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
    print("-" * 85)
    for idx, item in enumerate(fire['list'], 1):
        id_str = f"{idx:<3d}"
        print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}")
    print("-" * 85)
    
    # 总结
    print("\n" + "=" * 85)
    print("【七】结果总结")
    print("=" * 85)
    
    # 基本组合（按分组）
    print("\n  【基本组合】")
    for group_name in basic_group_max:
        print("    " + "-" * 70)
        print(f"    [{group_name}]")
        print(f"      最大值: {basic_group_max[group_name]['note']} = {basic_group_max[group_name]['val']:.2f}")
        print(f"      最小值: {basic_group_min[group_name]['note']} = {basic_group_min[group_name]['val']:.2f}")
    
    # 标准组合（按分组）
    print("\n  【标准组合】")
    for group_name in std_group_max:
        print("    " + "-" * 70)
        print(f"    [{group_name}]")
        print(f"      最大值: {std_group_max[group_name]['note']} = {std_group_max[group_name]['val']:.2f}")
        print(f"      最小值: {std_group_min[group_name]['note']} = {std_group_min[group_name]['val']:.2f}")
    
    # 准永久组合
    if perm_group_max and perm_group_min:
        print("\n  【准永久组合】")
        print("    " + "-" * 70)
        print(f"      最大值: {perm_group_max['note']} = {perm_group_max['val']:.2f}")
        print(f"      最小值: {perm_group_min['note']} = {perm_group_min['val']:.2f}")
    
    # 抗火组合
    print("\n  【抗火组合】")
    print("    " + "-" * 70)
    print(f"    组合值: {fire['max']['note']} = {fire['max']['val']:.2f}")
    
    print("\n" + "=" * 85)
    print("  计算书结束")
    print("=" * 85)
    
    # 恢复标准输出并关闭文件
    sys.stdout = tee.terminal
    tee.close()
    print(f"\n2012版计算书已保存到文件: {output_path}")


def print_combinations(lc: LoadCombination, output_file: str = "荷载组合计算书.txt") -> None:
    """打印2018版本所有组合的计算结果，并输出到文本文件"""
    import sys
    from datetime import datetime

    # 获取当前脚本所在的目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # 构建输出文件的完整路径
    output_path = os.path.join(script_dir, output_file)

    class Tee:
        def __init__(self, filename):
            self.terminal = sys.stdout
            self.log = open(filename, 'w', encoding='utf-8')
        
        def write(self, message):
            self.terminal.write(message)
            self.log.write(message)
        
        def flush(self):
            self.terminal.flush()
            self.log.flush()
        
        def close(self):
            self.log.close()

    tee = Tee(output_path)
    sys.stdout = tee

    print("=" * 85)
    print("                    荷 载 组 合 计 算 书 (2018版)")
    print("=" * 85)
    
    # 打印生成时间
    current_time = datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")
    print(f"\n生成时间: {current_time}")
    
    # 打印输入参数
    print("\n" + "=" * 85)
    print("【一】输入参数")
    print("=" * 85)
    
    print("\n【1.1】荷载效应值")
    print("-" * 60)
    print(f"  永久荷载 (D)      : {lc.loads['D']:>10.2f}")
    print(f"  楼面活荷载 (L)    : {lc.loads['L']:>10.2f}")
    print(f"  雪荷载 (S)        : {lc.loads['S']:>10.2f}")
    print(f"  正风压 (W+)       : {lc.loads['Wp']:>10.2f}")
    print(f"  负风压 (W-)       : {lc.loads['Wn']:>10.2f}")
    print(f"  屋面积灰荷载 (Du)  : {lc.loads['Du']:>10.2f}")
    print(f"  检修荷载 (Mtn)    : {lc.loads['Mtn']:>10.2f}")
    print(f"  水浮力荷载 (Fl)   : {lc.loads['Fl']:>10.2f}")
    print(f"  人防荷载 (Rf)     : {lc.loads['Rf']:>10.2f}")
    
    print("\n【1.2】组合值系数 (ψ_c)")
    print("-" * 60)
    print(f"  活载组合值系数 (ψ_c_L)    : {lc.psi_c['L']:>10.2f}")
    print(f"  雪载组合值系数 (ψ_c_S)    : {lc.psi_c['S']:>10.2f}")
    print(f"  风载组合值系数 (ψ_c_W)    : {lc.psi_c['W']:>10.2f}")
    print(f"  积灰荷载组合值系数 (ψ_c_Du) : {lc.psi_c['Du']:>10.2f}")
    
    print("\n【1.3】准永久值系数 (ψ_q)")
    print("-" * 60)
    print(f"  活载准永久值系数 (ψ_q_L)  : {lc.psi_q['L']:>10.2f}")
    print(f"  雪载准永久值系数 (ψ_q_S)  : {lc.psi_q['S']:>10.2f}")
    print(f"  积灰荷载准永久值系数 (ψ_q_Du): {lc.psi_q['Du']:>10.2f}")
    
    print("\n【1.4】分项系数 (γ)")
    print("-" * 60)
    print(f"  恒载不利时分项系数 (γ_G)  : {lc.gamma_G_bad:>10.2f}")
    print(f"  恒载有利时分项系数 (γ_G)  : {lc.gamma_G_good:>10.2f}")
    print(f"  可变荷载分项系数 (γ_Q)    : {lc.gamma_Q:>10.2f}")
    print(f"  水浮力分项系数 (γ_Fl)   : {lc.gamma_Fl:>10.2f}")
    print(f"  人防荷载分项系数 (γ_Rf)   : {lc.gamma_Rf:>10.2f}")
    print(f"  结构重要性系数 (γ_S)     : {lc.gamma_S:>10.2f}")
    
    print("\n【1.5】其他配置")
    print("-" * 60)
    combine_LS_str = "是" if lc.combine_LS else "否"
    print(f"  同时考虑活载与雪载        : {combine_LS_str:>10}")
    
    # 打印规范依据
    print("\n" + "=" * 85)
    print("【二】规范依据")
    print("=" * 85)
    print("\n  1. GB 50068-2018 《建筑结构可靠性设计统一标准》")
    print("  2. GB 50009-2012 《建筑结构荷载规范》")
    print("  3. GB 51249-2017 《建筑钢结构防火技术规范》")
    
    # 基本组合
    print("\n" + "=" * 85)
    print("【三】基本组合（承载能力极限状态）")
    print("=" * 85)
    print("\n  计算公式（GB 50068-2018）：")
    print("    当永久荷载起控制作用时（不利）：")
    print("      S = γ_G × S_G + γ_Q1 × S_Q1 + γ_Q × Σ(ψ_ci × S_Qi)")
    print("    当永久荷载有利时：")
    print("      S = γ_G × S_G + γ_Q1 × S_Q1 + γ_Q × Σ(ψ_ci × S_Qi)")
    print("    其中：")
    print("      γ_G = 1.3（不利）或 1.0（有利）")
    print("      γ_Q = 1.5")
    print("-" * 60)
    
    basic = lc.basic_2018()
    print(f"\n  共 {len(basic['list'])} 个组合")
    
    # 分类显示组合
    normal_items = []
    fl_items = []
    mtn_items = []
    rf_items = []
    for item in basic['list']:
        if 'Mtn' in item['expr']:
            mtn_items.append(item)
        elif 'Rf' in item['expr']:
            rf_items.append(item)
        elif 'Fl' in item['expr']:
            fl_items.append(item)
        else:
            normal_items.append(item)
    
    # 用于存储各分组的极值，用于结果总结
    basic_group_max = {}
    basic_group_min = {}
    
    # 打印普通组合
    if normal_items:
        max_g = max(normal_items, key=lambda x: x["val"])
        min_g = min(normal_items, key=lambda x: x["val"])
        basic_group_max['普通'] = max_g
        basic_group_min['普通'] = min_g
        print("\n  【普通组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(normal_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印水浮力组合（如果水浮力不为0）
    if fl_items and lc.loads['Fl'] != 0:
        max_g = max(fl_items, key=lambda x: x["val"])
        min_g = min(fl_items, key=lambda x: x["val"])
        basic_group_max['水浮力'] = max_g
        basic_group_min['水浮力'] = min_g
        print("\n  【水浮力组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(fl_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印检修荷载组合（如果检修荷载不为0）
    if mtn_items and lc.loads['Mtn'] != 0:
        max_g = max(mtn_items, key=lambda x: x["val"])
        min_g = min(mtn_items, key=lambda x: x["val"])
        basic_group_max['检修'] = max_g
        basic_group_min['检修'] = min_g
        print("\n  【检修荷载组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(mtn_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印人防荷载组合（如果人防荷载不为0）
    if rf_items and lc.loads['Rf'] != 0:
        max_g = max(rf_items, key=lambda x: x["val"])
        min_g = min(rf_items, key=lambda x: x["val"])
        basic_group_max['人防'] = max_g
        basic_group_min['人防'] = min_g
        print("\n  【人防荷载组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(rf_items, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 标准组合
    print("\n" + "=" * 85)
    print("【四】标准组合（正常使用极限状态）")
    print("=" * 85)
    print("\n  计算公式（GB 50068-2018）：")
    print("    S = S_Gk + S_Q1k + Σ(ψ_ci × S_Qik)")
    print("    其中：")
    print("      所有荷载分项系数均为 1.0")
    print("-" * 60)
    
    std = lc.standard()
    print(f"\n  共 {len(std['list'])} 个组合")
    
    # 分类显示组合
    normal_items_std = []
    fl_items_std = []
    mtn_items_std = []
    for item in std['list']:
        if 'Mtn' in item['expr']:
            mtn_items_std.append(item)
        elif 'Fl' in item['expr']:
            fl_items_std.append(item)
        else:
            normal_items_std.append(item)
    
    # 用于存储各分组的极值，用于结果总结
    std_group_max = {}
    std_group_min = {}
    
    # 打印普通组合
    if normal_items_std:
        max_g = max(normal_items_std, key=lambda x: x["val"])
        min_g = min(normal_items_std, key=lambda x: x["val"])
        std_group_max['普通'] = max_g
        std_group_min['普通'] = min_g
        print("\n  【普通组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(normal_items_std, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印水浮力组合（如果水浮力不为0）
    if fl_items_std and lc.loads['Fl'] != 0:
        max_g = max(fl_items_std, key=lambda x: x["val"])
        min_g = min(fl_items_std, key=lambda x: x["val"])
        std_group_max['水浮力'] = max_g
        std_group_min['水浮力'] = min_g
        print("\n  【水浮力组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(fl_items_std, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 打印检修荷载组合（如果检修荷载不为0）
    if mtn_items_std and lc.loads['Mtn'] != 0:
        max_g = max(mtn_items_std, key=lambda x: x["val"])
        min_g = min(mtn_items_std, key=lambda x: x["val"])
        std_group_max['检修'] = max_g
        std_group_min['检修'] = min_g
        print("\n  【检修荷载组合】")
        print("-" * 85)
        print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
        print("-" * 85)
        for idx, item in enumerate(mtn_items_std, 1):
            mark = ""
            if item['val'] == max_g['val']:
                mark = "  ★最大值"
            elif item['val'] == min_g['val']:
                mark = "  ☆最小值"
            id_str = f"{idx:<3d}"
            print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
        print("-" * 85)
    
    # 准永久组合
    print("\n" + "=" * 85)
    print("【五】准永久组合（正常使用极限状态）")
    print("=" * 85)
    print("\n  计算公式（GB 50068-2018）：")
    print("    S = S_Gk + Σ(ψ_qi × S_Qik)")
    print("    其中：")
    print("      ψ_qi 为准永久值系数")
    print("-" * 60)
    
    perm = lc.quasi_permanent()
    print(f"\n  共 {len(perm['list'])} 个组合")
    
    perm_group_max = None
    perm_group_min = None
    
    if perm['list']:
        perm_group_max = max(perm['list'], key=lambda x: x["val"])
        perm_group_min = min(perm['list'], key=lambda x: x["val"])
    
    print("-" * 85)
    print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
    print("-" * 85)
    for idx, item in enumerate(perm['list'], 1):
        mark = ""
        if perm_group_max and item['val'] == perm_group_max['val']:
            mark = "  ★最大值"
        elif perm_group_min and item['val'] == perm_group_min['val']:
            mark = "  ☆最小值"
        id_str = f"{idx:<3d}"
        print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}{mark:>10}")
    print("-" * 85)
    
    # 抗火组合
    print("\n" + "=" * 85)
    print("【六】抗火组合（偶然组合）")
    print("=" * 85)
    print("\n  计算公式（GB 51249-2017 式 4.1.3-1）：")
    print("    S = 1.0 × S_G + 0.5 × S_L")
    print("-" * 60)
    
    fire = lc.fire_combination()
    print(f"\n  共 {len(fire['list'])} 个组合")
    print("-" * 85)
    print(f"  {'ID':<4}  {'组合表达式':<32}  {'组合值':^12}      {'说明':<25}{'':>10}")
    print("-" * 85)
    for idx, item in enumerate(fire['list'], 1):
        id_str = f"{idx:<3d}"
        print(f"  {id_str:<4}  {item['expr']:<32}  {item['val']:>12.2f}      {item['note']:<25}")
    print("-" * 85)
    
    # 总结
    print("\n" + "=" * 85)
    print("【七】结果总结")
    print("=" * 85)
    
    # 基本组合（按分组）
    print("\n  【基本组合】")
    for group_name in basic_group_max:
        print("    " + "-" * 70)
        print(f"    [{group_name}]")
        print(f"      最大值: {basic_group_max[group_name]['note']} = {basic_group_max[group_name]['val']:.2f}")
        print(f"      最小值: {basic_group_min[group_name]['note']} = {basic_group_min[group_name]['val']:.2f}")
    
    # 标准组合（按分组）
    print("\n  【标准组合】")
    for group_name in std_group_max:
        print("    " + "-" * 70)
        print(f"    [{group_name}]")
        print(f"      最大值: {std_group_max[group_name]['note']} = {std_group_max[group_name]['val']:.2f}")
        print(f"      最小值: {std_group_min[group_name]['note']} = {std_group_min[group_name]['val']:.2f}")
    
    # 准永久组合
    if perm_group_max and perm_group_min:
        print("\n  【准永久组合】")
        print("    " + "-" * 70)
        print(f"      最大值: {perm_group_max['note']} = {perm_group_max['val']:.2f}")
        print(f"      最小值: {perm_group_min['note']} = {perm_group_min['val']:.2f}")
    
    # 抗火组合
    print("\n  【抗火组合】")
    print("    " + "-" * 70)
    print(f"    组合值: {fire['max']['note']} = {fire['max']['val']:.2f}")
    
    print("\n" + "=" * 85)
    print("  计算书结束")
    print("=" * 85)
    
    # 恢复标准输出并关闭文件
    sys.stdout = tee.terminal
    tee.close()
    print(f"\n2018版计算书已保存到文件: {output_path}")


if __name__ == "__main__":
    # 示例荷载数据（可根据实际工程修改）
    lc = LoadCombination(
        D=0.4,      # 恒载效应
        L=0.5,       # 活载效应
        S=0.4,       # 雪载效应
        Wp=0.473,    # 正风压效应
        Wn=-1.345,   # 负风压效应
        Du=0,        # 屋面积灰荷载效应
        Mtn=0.1,     # 检修荷载
        Fl=0.6,      # 水浮力荷载效应
        Rf=0.8,      # 人防荷载效应
    )

    # 同时输出两个版本
    print_combinations_2012(lc)
    print()
    print_combinations(lc)
