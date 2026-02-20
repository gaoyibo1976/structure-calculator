"""
轴心受压构件耐火验算测试模块

本模块测试多种典型算例，分析是否存在"最终温度大于临界温度但强度验算满足"的规律
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_material_properties import get_steel_material_properties
from steel.core.steel_section_properties import circular_hollow_section
from steel.core.steel_structrue import get_stability_coefficient
from steel.core.steel_fire_protection import (
    get_critical_temperature_by_R_prime,
    get_expanding_coating_equivalent_thermal_resistance,
    _get_heat_transfer_expanding,
    get_steel_temperature_time_history_standard,
    get_structural_steel_design_strength_at_high_temp
)

import math

PI = math.pi


def calculate_axial_compression_fire_resistance(D, t, L0, N, steel_grade, tm, net_reduction=0.98):
    """
    计算轴心受压构件耐火验算
    
    参数:
D: 圆管截面外径（mm）
t: 圆管截面壁厚（mm）
L0: 构件计算长度（mm）
N: 轴心压力设计值（kN）
steel_grade: 钢材等级（如'Q235'）
tm: 耐火极限设计时间（min）
net_reduction: 净截面折减系数
    
    返回: 计算结果字典
    """
    try:
        f = get_steel_material_properties(steel_grade, t)['f']
        fy = get_steel_material_properties(steel_grade, t)['fy']
        E = get_steel_material_properties(steel_grade, t)['E']
        
        A = circular_hollow_section(D, t)['A']
        An = A * net_reduction
        ix = circular_hollow_section(D, t)['ix']
        F_V = circular_hollow_section(D, t)['F_V']
        
        lambda_ = L0 / ix
        lambda_n = lambda_ / PI * math.sqrt(fy / E)
        
        psi = get_stability_coefficient(lambda_n, f, "b")
        
        R = N * 1000 / (An * f)
        R_prime = N * 1000 / (psi * A * f)
        lambda_fy = lambda_ * math.sqrt(fy / 235)
        
        Td = get_critical_temperature_by_R_prime(R_prime, lambda_fy, 'structural')
        
        Ts0 = 20
        Ri = get_expanding_coating_equivalent_thermal_resistance(Td, Ts0, tm * 60, F_V)
        alpha = _get_heat_transfer_expanding(Ri)
        
        time_history = get_steel_temperature_time_history_standard(
            alpha=alpha,
            fire_type='fiber',
            Tg0=20,
            F_V=F_V,
            time_step=5,
            total_time=tm,
            Ts0=Ts0
        )
        
        final_Ts = time_history[-1][1]
        
        eta_final, f_T_final = get_structural_steel_design_strength_at_high_temp(f, final_Ts)
        
        if eta_final <= 0:
            return {
                'error': f"强度折减系数eta_final为零或负值，钢构件温度过高（{final_Ts:.1f}℃）"
            }
        
        lambda_n_final = lambda_n / math.sqrt(eta_final)
        psi_final = get_stability_coefficient(lambda_n_final, f, "b")
        
        sigma_stability = N * 1000 / (psi_final * A)
        f_R = eta_final * f
        
        sigma_net = N * 1000 / An
        f_R_net = eta_final * f
        
        fire_verification_passed = final_Ts <= Td
        stability_passed = sigma_stability <= f_R
        net_section_passed = sigma_net <= f_R_net
        strength_passed = stability_passed and net_section_passed
        
        return {
            'D': D,
            't': t,
            'L0': L0,
            'N': N,
            'steel_grade': steel_grade,
            'tm': tm,
            'f': f,
            'fy': fy,
            'E': E,
            'A': A,
            'An': An,
            'ix': ix,
            'F_V': F_V,
            'lambda_': lambda_,
            'lambda_n': lambda_n,
            'psi': psi,
            'R': R,
            'R_prime': R_prime,
            'lambda_fy': lambda_fy,
            'Td': Td,
            'Ri': Ri,
            'alpha': alpha,
            'final_Ts': final_Ts,
            'eta_final': eta_final,
            'f_T_final': f_T_final,
            'lambda_n_final': lambda_n_final,
            'psi_final': psi_final,
            'sigma_stability': sigma_stability,
            'f_R': f_R,
            'sigma_net': sigma_net,
            'f_R_net': f_R_net,
            'fire_verification_passed': fire_verification_passed,
            'stability_passed': stability_passed,
            'net_section_passed': net_section_passed,
            'strength_passed': strength_passed,
            'fire_verification_result': f"耐火验算{'通过' if fire_verification_passed else '不通过'}: Ts = {final_Ts:.3f} ℃ {'≤' if fire_verification_passed else '>'} Td = {Td:.3f} ℃",
            'stability_verification_result': f"整体稳定性验算{'通过' if stability_passed else '不通过'}: σ = {sigma_stability:.2f} N/mm² {'≤' if stability_passed else '>'} η·f = {f_R:.2f} N/mm²",
            'net_section_verification_result': f"净截面强度验算{'通过' if net_section_passed else '不通过'}: σ = {sigma_net:.2f} N/mm² {'≤' if net_section_passed else '>'} η·f = {f_R_net:.2f} N/mm²",
            'strength_verification_result': f"强度验算{'通过' if strength_passed else '不通过'}"
        }
    except Exception as e:
        return {
            'error': str(e)
        }


def print_case_result(case_num, result, output_file=None):
    """
    打印单个算例的计算结果
    
    参数:
        case_num: 算例编号
        result: 计算结果字典
        output_file: 输出文件对象
    """
    def write_line(line):
        print(line)
        if output_file:
            output_file.write(line + '\n')
    
    if 'error' in result:
        write_line(f"\n{'='*70}")
        write_line(f"算例{case_num}: 计算失败")
        write_line(f"{'='*70}")
        write_line(f"错误信息: {result['error']}")
        return
    
    write_line(f"\n{'='*70}")
    write_line(f"算例{case_num}: {result['steel_grade']}钢材, D={result['D']}mm, t={result['t']}mm, L0={result['L0']}mm, N={result['N']}kN, tm={result['tm']}min")
    write_line(f"{'='*70}")
    
    write_line(f"\n基本参数:")
    write_line(f"   钢材设计强度 f = {result['f']} N/mm²")
    write_line(f"   截面面积 A = {result['A']:.2f} mm²")
    write_line(f"   净截面面积 An = {result['An']:.2f} mm²")
    write_line(f"   回转半径 i = {result['ix']:.2f} mm")
    write_line(f"   截面形状系数 F/V = {result['F_V']:.2f} m⁻¹")
    write_line(f"   长细比 λ = {result['lambda_']:.4f}")
    write_line(f"   归一化长细比 λn = {result['lambda_n']:.4f}")
    write_line(f"   稳定性系数 ψ = {result['psi']:.4f}")
    write_line(f"   荷载比 R = {result['R']:.3f}")
    write_line(f"   稳定荷载比 R' = {result['R_prime']:.3f}")
    write_line(f"   λ√(fy/235) = {result['lambda_fy']:.2f}")
    
    write_line(f"\n耐火验算:")
    write_line(f"   临界温度 Td = {result['Td']:.1f} ℃")
    write_line(f"   等效热阻 Ri = {result['Ri']:.6f} m²·℃/W")
    write_line(f"   综合传热系数 α = {result['alpha']:.2f} W/(m²·℃)")
    write_line(f"   最终钢构件温度 Ts = {result['final_Ts']:.3f} ℃")
    temp_ratio = result['final_Ts'] / result['Td']
    write_line(f"   温度比值 Ts/Td = {temp_ratio:.4f}")
    write_line(f"   {result['fire_verification_result']}")
    
    write_line(f"\n强度验算:")
    write_line(f"   最终温度下强度折减系数 η = {result['eta_final']:.3f}")
    write_line(f"   最终温度下钢材设计强度 f(Ts) = {result['f_T_final']:.1f} N/mm²")
    write_line(f"   最终温度下归一化长细比 λn = {result['lambda_n_final']:.4f}")
    write_line(f"   最终温度下稳定性系数 ψ = {result['psi_final']:.4f}")
    write_line(f"   稳定应力 σ = N/(ψ·A) = {result['sigma_stability']:.2f} N/mm²")
    write_line(f"   高温下设计强度 η·f = {result['f_R']:.2f} N/mm²")
    write_line(f"   {result['stability_verification_result']}")
    write_line(f"   净截面应力 σ = N/An = {result['sigma_net']:.2f} N/mm²")
    write_line(f"   {result['net_section_verification_result']}")
    write_line(f"   {result['strength_verification_result']}")
    
    write_line(f"\n规律分析:")
    temp_exceeds_critical = not result['fire_verification_passed']
    strength_ok = result['strength_passed']
    
    if temp_exceeds_critical and strength_ok:
        write_line(f"   ⚠️  符合规律: 最终温度({result['final_Ts']:.1f}℃) > 临界温度({result['Td']:.1f}℃)，但强度验算通过")
    elif temp_exceeds_critical and not strength_ok:
        write_line(f"   ❌ 最终温度({result['final_Ts']:.1f}℃) > 临界温度({result['Td']:.1f}℃)，强度验算不通过")
    elif not temp_exceeds_critical and strength_ok:
        write_line(f"   ✅ 最终温度({result['final_Ts']:.1f}℃) ≤ 临界温度({result['Td']:.1f}℃)，强度验算通过")
    else:
        write_line(f"   ⚠️  最终温度({result['final_Ts']:.1f}℃) ≤ 临界温度({result['Td']:.1f}℃)，但强度验算不通过")


def test_typical_cases():
    """
    测试多种典型算例
    """
    print("\n" + "="*70)
    print("轴心受压构件耐火验算测试")
    print("测试目的: 分析是否存在'最终温度大于临界温度但强度验算满足'的规律")
    print("="*70)
    
    test_cases = [
        {"name": "标准工况", "D": 121, "t": 8, "L0": 6000, "N": 100, "steel_grade": "Q235", "tm": 90},
        {"name": "小截面", "D": 89, "t": 6, "L0": 4000, "N": 80, "steel_grade": "Q235", "tm": 60},
        {"name": "大截面", "D": 159, "t": 10, "L0": 8000, "N": 200, "steel_grade": "Q235", "tm": 120},
        {"name": "高荷载", "D": 121, "t": 8, "L0": 6000, "N": 150, "steel_grade": "Q235", "tm": 90},
        {"name": "低荷载", "D": 121, "t": 8, "L0": 6000, "N": 50, "steel_grade": "Q235", "tm": 90},
        {"name": "短构件", "D": 121, "t": 8, "L0": 3000, "N": 100, "steel_grade": "Q235", "tm": 90},
        {"name": "长构件", "D": 121, "t": 8, "L0": 9000, "N": 100, "steel_grade": "Q235", "tm": 90},
        {"name": "Q345钢材", "D": 121, "t": 8, "L0": 6000, "N": 150, "steel_grade": "Q345", "tm": 90},
        {"name": "短耐火极限", "D": 121, "t": 8, "L0": 6000, "N": 100, "steel_grade": "Q235", "tm": 60},
        {"name": "长耐火极限", "D": 121, "t": 8, "L0": 6000, "N": 100, "steel_grade": "Q235", "tm": 180}
    ]
    
    output_filename = "steel/test/轴心受压构件耐火验算测试结果.txt"
    
    with open(output_filename, 'w', encoding='utf-8') as output_file:
        def write_line(line):
            print(line)
            output_file.write(line + '\n')
        
        write_line("="*70)
        write_line("轴心受压构件耐火验算测试")
        write_line("测试目的: 分析是否存在'最终温度大于临界温度但强度验算满足'的规律")
        write_line("="*70)
        
        results = []
        for i, case in enumerate(test_cases, 1):
            result = calculate_axial_compression_fire_resistance(
                case["D"], case["t"], case["L0"], case["N"], case["steel_grade"], case["tm"]
            )
            results.append((case["name"], result))
            print_case_result(i, result, output_file)
        
        write_line(f"\n{'='*70}")
        write_line("测试总结")
        write_line(f"{'='*70}")
        
        total_cases = len(results)
        temp_exceeds_critical_count = 0
        strength_ok_count = 0
        both_pattern_count = 0
        
        for name, result in results:
            if 'error' in result:
                continue
            
            temp_exceeds_critical = not result['fire_verification_passed']
            strength_ok = result['strength_passed']
            
            if temp_exceeds_critical:
                temp_exceeds_critical_count += 1
            
            if strength_ok:
                strength_ok_count += 1
            
            if temp_exceeds_critical and strength_ok:
                both_pattern_count += 1
        
        temp_ratios = []
        for name, result in results:
            if 'error' not in result:
                temp_ratio = result['final_Ts'] / result['Td']
                temp_ratios.append(temp_ratio)
        
        write_line(f"\n总测试算例数: {total_cases}")
        write_line(f"最终温度 > 临界温度的算例数: {temp_exceeds_critical_count} ({temp_exceeds_critical_count/total_cases*100:.1f}%)")
        write_line(f"强度验算通过的算例数: {strength_ok_count} ({strength_ok_count/total_cases*100:.1f}%)")
        write_line(f"符合'最终温度 > 临界温度但强度验算通过'规律的算例数: {both_pattern_count} ({both_pattern_count/total_cases*100:.1f}%)")
        
        if temp_ratios:
            write_line(f"\n温度比值 Ts/Td 统计:")
            write_line(f"   平均值: {sum(temp_ratios)/len(temp_ratios):.4f}")
            write_line(f"   最大值: {max(temp_ratios):.4f}")
            write_line(f"   最小值: {min(temp_ratios):.4f}")
            write_line(f"   超过临界温度的算例温度比值:")
            for i, (name, result) in enumerate(results, 1):
                if 'error' not in result:
                    temp_ratio = result['final_Ts'] / result['Td']
                    if temp_ratio > 1.0:
                        write_line(f"      算例{i} ({name}): {temp_ratio:.4f}")
        
        if both_pattern_count == temp_exceeds_critical_count and temp_exceeds_critical_count > 0:
            write_line(f"\n结论: ✅ 所有最终温度 > 临界温度的算例，强度验算都通过，规律成立！")
        elif both_pattern_count > 0:
            write_line(f"\n结论: ⚠️  部分算例符合'最终温度 > 临界温度但强度验算通过'的规律")
        else:
            write_line(f"\n结论: ❌ 没有算例符合'最终温度 > 临界温度但强度验算通过'的规律")
    
    print(f"\n测试结果已保存到文件: {output_filename}")


if __name__ == "__main__":
    test_typical_cases()
