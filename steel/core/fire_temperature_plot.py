"""
火灾升温曲线绘图模块

本模块用于生成不同类型火灾的升温曲线图形，
based on GB 51249-2017《建筑钢结构防火技术规范》
"""

import sys
import os

# 设置matplotlib后端为TkAgg，用于图形窗口显示
import matplotlib
matplotlib.use('TkAgg')

import matplotlib.pyplot as plt
import numpy as np

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_standard_fire_temperature


def plot_fire_temperature_curve(total_time=180, fire_types=None, Tg0=20, save_path=None):
    """
    绘制火灾升温曲线
    
    参数:
        total_time (float): 火灾持续时间 (min)，默认120分钟
        fire_types (list): 火灾类型列表，默认包含['fiber', 'hydrocarbon']
        Tg0 (float): 火灾前室内环境的温度 (℃)，默认20℃
        save_path (str): 图形保存路径，若为None则不保存
    
    返回:
        None: 直接显示图形
    """
    if fire_types is None:
        fire_types = ['fiber', 'hydrocarbon']
    
    # 创建图形
    fig = plt.figure(figsize=(10, 6), facecolor="#f1f1f1")
    left, bottom, width, height = 0.1, 0.1, 0.85, 0.8
    fig.add_axes((left, bottom, width, height), facecolor="#f1f1f1")
    plt.rcParams['font.sans-serif'] = ['SimHei']
    
    # 设置标题
    plt.title('火灾升温曲线 (GB 51249-2017)')
    
    # 生成时间点
    time_points = np.linspace(0, total_time, 1000)
    
    # 火灾类型名称映射
    fire_type_names = {
        'fiber': '纤维类火灾',
        'hydrocarbon': '烃类火灾'
    }
    
    # 绘制不同火灾类型的升温曲线
    for fire_type in fire_types:
        temperatures = []
        for t in time_points:
            Tg = get_standard_fire_temperature(t, fire_type, Tg0)
            temperatures.append(Tg)
        
        # 绘制曲线
        plt.plot(time_points, temperatures, label=fire_type_names.get(fire_type, fire_type))
    
    # 设置坐标轴刻度
    plt.xticks(np.arange(0, total_time + 10, 10))
    plt.yticks(np.arange(0, 1200, 100))
    
    # 添加网格
    plt.grid()
    
    # 设置坐标轴标签
    plt.xlabel('时间 (min)')
    plt.ylabel('温度 (℃)')
    
    # 添加图例
    plt.legend()
    
    # 显示图形
    plt.show()
    
    # 保存图形
    if not save_path:
        save_path = '火灾升温曲线'
    fig.savefig(save_path, dpi=600, facecolor="#f1f1f1")
    print(f"图形已保存到: {save_path}")
    
    # 关闭图形，释放资源
    plt.close()
    
    return 0


def compare_fire_temperatures(time_points, fire_types=None, Tg0=20):
    """
    比较不同火灾类型在指定时间点的温度
    
    参数:
        time_points (list): 时间点列表 (min)
        fire_types (list): 火灾类型列表，默认包含['fiber', 'hydrocarbon']
        Tg0 (float): 火灾前室内环境的温度 (℃)，默认20℃
    
    返回:
        dict: 不同火灾类型在各时间点的温度
    """
    if fire_types is None:
        fire_types = ['fiber', 'hydrocarbon']
    
    results = {}
    for fire_type in fire_types:
        temperatures = []
        for t in time_points:
            Tg = get_standard_fire_temperature(t, fire_type, Tg0)
            temperatures.append(Tg)
        results[fire_type] = temperatures
    
    return results


if __name__ == "__main__":
    # 示例1: 绘制120分钟的火灾升温曲线
    print("示例1: 绘制120分钟的火灾升温曲线")
    plot_fire_temperature_curve()
    
    # 示例2: 绘制60分钟的火灾升温曲线并保存
    # print("\n示例2: 绘制60分钟的火灾升温曲线")
    # plot_fire_temperature_curve(total_time=60)
    
    # 示例3: 比较不同火灾类型在关键时间点的温度
    # print("\n示例3: 比较不同火灾类型在关键时间点的温度")
    # key_time_points = [1, 5, 10, 15, 20, 30, 60, 90, 120]
    # comparison_results = compare_fire_temperatures(key_time_points)
    # 
    # print("时间点(min) | 纤维类火灾(℃) | 烃类火灾(℃)")
    # print("-" * 50)
    # for i, t in enumerate(key_time_points):
    #     fiber_temp = comparison_results['fiber'][i]
    #     hydro_temp = comparison_results['hydrocarbon'][i]
    #     print(f"{t:10} | {fiber_temp:13.1f} | {hydro_temp:10.1f}")
