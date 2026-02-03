# 简单的matplotlib测试脚本
import matplotlib
print("Matplotlib版本:", matplotlib.__version__)

# 尝试使用不同的后端
backends = ['Agg', 'TkAgg', 'Qt5Agg']
for backend in backends:
    try:
        matplotlib.use(backend)
        import matplotlib.pyplot as plt
        print(f"成功加载后端: {backend}")
        
        # 创建一个简单的图形
        fig, ax = plt.subplots()
        ax.plot([1, 2, 3], [4, 5, 6])
        ax.set_title('测试图形')
        
        # 保存图形
        save_path = f'test_{backend}.png'
        fig.savefig(save_path)
        print(f"成功保存图形: {save_path}")
        
        plt.close()
    except Exception as e:
        print(f"加载后端 {backend} 失败: {e}")