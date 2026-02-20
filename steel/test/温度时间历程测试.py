import sys
import os

# 设置matplotlib后端为TkAgg，用于图形窗口显示
import matplotlib
matplotlib.use('TkAgg')

import matplotlib.pyplot as plt
import numpy as np

# 将项目根目录添加到 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from steel.core.steel_fire_protection import get_steel_temperature_time_history_standard, _get_heat_transfer_no_insulation, _get_heat_transfer_non_expanding, _get_heat_transfer_expanding, get_standard_fire_temperature

print("测试钢构件温度时间历史计算")
print("=" * 60)

# 测试参数
Tg0 = 20  # 初始火灾温度
F_V = 100  # 截面系数
time_step = 60  # 时间步长（秒），延长时间后使用更大的时间步长
total_time = 180  # 总计算时间（分钟），延长到180分钟
Ts0 = 20  # 钢构件初始温度

# 存储所有测试数据
test_data = {}

# 测试无防火保护钢构件温度随时间变化（纤维类火灾）
print("无防火保护钢构件温度随时间变化（纤维类火灾）:")
# 计算无防火保护时的综合传热系数（使用初始温度）
alpha_no_insulation = _get_heat_transfer_no_insulation(Tg0 + 100, Ts0)  # 使用一个初始温度差

time_history = get_steel_temperature_time_history_standard(
    alpha=alpha_no_insulation, fire_type='fiber', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)

# 提取时间和温度数据
times_fiber_no_insulation = []
temperatures_fiber_no_insulation = []
environment_temperatures_fiber_no_insulation = []

for t, temp in time_history:
    Tg = get_standard_fire_temperature(t, 'fiber', Tg0)
    print(f"时间={t}min, 环境温度={Tg:.1f}℃, 钢构件温度={temp:.1f}℃")
    times_fiber_no_insulation.append(t)
    temperatures_fiber_no_insulation.append(temp)
    environment_temperatures_fiber_no_insulation.append(Tg)

# 存储数据
test_data['fiber_no_insulation'] = {
    'times': times_fiber_no_insulation,
    'temperatures': temperatures_fiber_no_insulation,
    'environment_temperatures': environment_temperatures_fiber_no_insulation,
    'label': '无防火保护（纤维类火灾）'
}

print()

# 测试无防火保护钢构件温度随时间变化（烃类火灾）
print("无防火保护钢构件温度随时间变化（烃类火灾）:")
time_history = get_steel_temperature_time_history_standard(
    alpha=alpha_no_insulation, fire_type='hydrocarbon', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)

# 提取时间和温度数据
times_hydrocarbon_no_insulation = []
temperatures_hydrocarbon_no_insulation = []
environment_temperatures_hydrocarbon_no_insulation = []

for t, temp in time_history:
    Tg = get_standard_fire_temperature(t, 'hydrocarbon', Tg0)
    print(f"时间={t}min, 环境温度={Tg:.1f}℃, 钢构件温度={temp:.1f}℃")
    times_hydrocarbon_no_insulation.append(t)
    temperatures_hydrocarbon_no_insulation.append(temp)
    environment_temperatures_hydrocarbon_no_insulation.append(Tg)

# 存储数据
test_data['hydrocarbon_no_insulation'] = {
    'times': times_hydrocarbon_no_insulation,
    'temperatures': temperatures_hydrocarbon_no_insulation,
    'environment_temperatures': environment_temperatures_hydrocarbon_no_insulation,
    'label': '无防火保护（烃类火灾）'
}

print()

# 测试有防火保护钢构件温度随时间变化（纤维类火灾）
print("有防火保护钢构件温度随时间变化（纤维类火灾）:")

# 测试参数 - 使用指定的综合热传递系数
specified_alpha = 10.0  # 指定的综合热传递系数 W/(m²·℃)

# 轻质防火保护层
print("轻质防火保护层:")
print(f"   综合传热系数: {specified_alpha:.2f}W/(m²·℃)")
time_history = get_steel_temperature_time_history_standard(
    alpha=specified_alpha, fire_type='fiber', Tg0=Tg0, F_V=F_V, time_step=time_step, total_time=total_time, Ts0=Ts0
)

# 提取时间和温度数据
times_fiber_protected = []
temperatures_fiber_protected = []
environment_temperatures_fiber_protected = []

for t, temp in time_history:
    Tg = get_standard_fire_temperature(t, 'fiber', Tg0)
    print(f"时间={t}min, 环境温度={Tg:.1f}℃, 钢构件温度={temp:.1f}℃")
    times_fiber_protected.append(t)
    temperatures_fiber_protected.append(temp)
    environment_temperatures_fiber_protected.append(Tg)

# 存储数据
test_data['fiber_protected'] = {
    'times': times_fiber_protected,
    'temperatures': temperatures_fiber_protected,
    'environment_temperatures': environment_temperatures_fiber_protected,
    'label': f'有防火保护（α={specified_alpha:.2f}W/(m²·℃)）'
}


# 绘制钢构件温度时间历史曲线
def plot_temperature_time_history(test_data, total_time=30, save_path=None):
    """
    绘制钢构件温度时间历史曲线
    
    参数:
        test_data (dict): 测试数据字典
        total_time (float): 总计算时间 (min)
        save_path (str): 图形保存路径，若为None则不保存
    """
    # 创建图形
    fig = plt.figure(figsize=(12, 8), facecolor="#f1f1f1")
    left, bottom, width, height = 0.1, 0.1, 0.85, 0.8
    fig.add_axes((left, bottom, width, height), facecolor="#f1f1f1")
    plt.rcParams['font.sans-serif'] = ['SimHei']
    
    # 设置标题
    plt.title('钢构件温度时间历史曲线 (GB 51249-2017)')
    
    # 绘制不同测试算例的温度曲线
    for case_name, data in test_data.items():
        if case_name in ['fiber_no_insulation', 'hydrocarbon_no_insulation']:
            # 无防火保护的曲线使用圆圈标记的实线
            plt.plot(data['times'], data['temperatures'], 'o-', linewidth=2, label=data['label'])
        else:
            # 有防火保护的曲线使用方块标记的实线
            plt.plot(data['times'], data['temperatures'], 's-', linewidth=2, label=data['label'])
    
    # 绘制环境温度曲线（纤维类火灾）
    if 'fiber_no_insulation' in test_data:
        fiber_env_data = test_data['fiber_no_insulation']
        plt.plot(fiber_env_data['times'], fiber_env_data['environment_temperatures'], 'r--', linewidth=1.5, label='环境温度（纤维类火灾）')
    
    if 'hydrocarbon_no_insulation' in test_data:
        hydro_env_data = test_data['hydrocarbon_no_insulation']
        plt.plot(hydro_env_data['times'], hydro_env_data['environment_temperatures'], 'g--', linewidth=1.5, label='环境温度（烃类火灾）')
    
    # 设置坐标轴刻度
    plt.xticks(np.arange(0, total_time + 20, 20))
    plt.yticks(np.arange(0, 1100, 100))
    
    # 添加网格
    plt.grid(True, linestyle='--', alpha=0.7)
    
    # 设置坐标轴标签
    plt.xlabel('时间 (min)')
    plt.ylabel('温度 (℃)')
    
    # 添加图例
    plt.legend(loc='upper right', bbox_to_anchor=(1, 1), fontsize=10)
    
    # 调整布局，为图例留出空间
    plt.subplots_adjust(right=0.75)
    
    # 显示图形
    plt.show()
    
    # 保存图形
    if not save_path:
        save_path = '钢构件温度时间历史曲线'
    fig.savefig(save_path, dpi=600, facecolor="#f1f1f1", bbox_inches='tight')
    print(f"\n图形已保存到: {save_path}")
    
    # 关闭图形，释放资源
    plt.close()


# 绘制曲线
print("\n绘制钢构件温度时间历史曲线...")
plot_temperature_time_history(test_data, total_time=total_time)
