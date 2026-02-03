# 首先设置matplotlib后端为Agg
import matplotlib
matplotlib.use('Agg')

# 然后再导入其他模块
import sys
import os
import matplotlib.pyplot as plt
import numpy as np

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from steel.core.steel_fire_protection import get_fire_temperature

# 测试函数
def test_plot():
    print("测试火灾升温曲线绘制")
    
    # 创建图形
    fig = plt.figure(figsize=(10, 6), facecolor="#f1f1f1")
    left, bottom, width, height = 0.1, 0.1, 0.85, 0.8
    fig.add_axes((left, bottom, width, height), facecolor="#f1f1f1")
    plt.rcParams['font.sans-serif'] = ['SimHei']
    
    # 设置标题
    plt.title('火灾升温曲线 (GB 51249-2017)')
    
    # 生成时间点
    total_time = 120
    time_points = np.linspace(0, total_time, 1000)
    
    # 绘制纤维类火灾曲线
    fiber_temperatures = []
    for t in time_points:
        Tg = get_fire_temperature(t, 'fiber', 20)
        fiber_temperatures.append(Tg)
    plt.plot(time_points, fiber_temperatures, label='纤维类火灾')
    
    # 绘制烃类火灾曲线
    hydro_temperatures = []
    for t in time_points:
        Tg = get_fire_temperature(t, 'hydrocarbon', 20)
        hydro_temperatures.append(Tg)
    plt.plot(time_points, hydro_temperatures, label='烃类火灾')
    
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
    
    # 保存图形
    save_path = '火灾升温曲线测试'
    fig.savefig(save_path, dpi=600, facecolor="#f1f1f1")
    print(f"图形已保存到: {save_path}")
    
    # 尝试自动打开图片文件
    try:
        os.startfile(save_path)
        print("图片已自动打开")
    except Exception as e:
        print(f"无法自动打开图片: {e}")
        print(f"请手动打开图片文件: {save_path}")
    
    # 关闭图形，释放资源
    plt.close()
    
    print("测试完成")

if __name__ == "__main__":
    test_plot()
