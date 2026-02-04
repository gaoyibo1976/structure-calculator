import os
import sys
import matplotlib

# 使用TkAgg后端
matplotlib.use('TkAgg')

import matplotlib.pyplot as plt
import numpy as np

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_standard_fire_temperature, get_high_space_fire_temperature

def test_high_space_temperature_curve():
    """
    测试高大空间升温曲线，并与标准升温曲线进行对比
    """
    print("\n=== 高大空间升温曲线测试 ===\n")
    
    # 测试参数
    Tg0 = 20  # 初始环境温度(℃)
    total_time = 180  # 总测试时间(min)
    time_points = np.linspace(0, total_time, 1000)  # 时间点(0-180min)
    
    # 高大空间参数
    x_values = [0, 5, 10]  # 不同水平距离(m)
    z = 2  # 垂直距离(m)
    Ts_high = 500  # 最高空气升温(℃)
    beta = 0.1  # 火灾增长系数
    b = 1  # 火源边缘距离(m)
    eta = 0.5  # 温度衰减系数
    mu = 10  # 系数
    
    # 计算标准升温曲线
    standard_temperatures = []
    for t in time_points:
        Tg = get_standard_fire_temperature(t, 'fiber', Tg0)
        standard_temperatures.append(Tg)
    
    # 计算不同水平距离的高大空间升温曲线
    high_space_temperatures = {}
    for x in x_values:
        temps = []
        for t in time_points:
            Tg = get_high_space_fire_temperature(t, x, z, Ts_high, beta, b, eta, mu, Tg0)
            temps.append(Tg)
        high_space_temperatures[x] = temps
    
    # 创建图形
    fig = plt.figure(figsize=(10, 6), facecolor="#f1f1f1")
    left, bottom, width, height = 0.1, 0.1, 0.85, 0.8
    fig.add_axes((left, bottom, width, height), facecolor="#f1f1f1")
    plt.rcParams['font.sans-serif'] = ['SimHei']
    
    # 设置标题
    plt.title('高大空间升温曲线与标准升温曲线对比')
    
    # 绘制曲线
    plt.plot(time_points, standard_temperatures, 'r-', linewidth=2, label='标准升温曲线 (ISO 834-1:1999)')
    
    colors = ['b', 'g', 'm']
    for i, x in enumerate(x_values):
        plt.plot(time_points, high_space_temperatures[x], f'{colors[i]}-', linewidth=2, 
                 label=f'高大空间升温曲线 (x={x}m)')
    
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
    
    # 保存图表
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
    os.makedirs(output_dir, exist_ok=True)
    save_path = os.path.join(output_dir, 'high_space_vs_standard_temperature.png')
    fig.savefig(save_path, dpi=600, facecolor="#f1f1f1")
    print(f"图形已保存到: {save_path}")
    
    # 关闭图形，释放资源
    plt.close()
    
    # 计算每30分钟的温度数据（用于打印对比）
    key_time_points = [0, 30, 60, 90, 120, 150, 180]
    print_standard_temps = []
    print_high_space_temps = {}
    
    for t in key_time_points:
        # 计算标准曲线温度
        std_temp = get_standard_fire_temperature(t, 'fiber', Tg0)
        print_standard_temps.append(std_temp)
        
        # 计算高大空间曲线温度
        for x in x_values:
            if x not in print_high_space_temps:
                print_high_space_temps[x] = []
            hs_temp = get_high_space_fire_temperature(t, x, z, Ts_high, beta, b, eta, mu, Tg0)
            print_high_space_temps[x].append(hs_temp)
    
    # 打印部分数据对比
    print("\n=== 温度数据对比 (每30分钟) ===")
    print(f"时间(min) | 标准曲线(℃) | 高大空间(x=0m)(℃) | 高大空间(x=5m)(℃) | 高大空间(x=10m)(℃)")
    print("-" * 90)
    
    for i, t in enumerate(key_time_points):
        std_temp = print_standard_temps[i]
        hs_temp_0 = print_high_space_temps[0][i]
        hs_temp_5 = print_high_space_temps[5][i]
        hs_temp_10 = print_high_space_temps[10][i]
        print(f"{t:8} | {std_temp:12.1f} | {hs_temp_0:18.1f} | {hs_temp_5:18.1f} | {hs_temp_10:18.1f}")
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_high_space_temperature_curve()
