import sys
import os
from datetime import datetime

# 添加项目根目录到sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from concrete.core.material_params import get_conc_params

# 收集数据
data = []
fcuk_values = [v / 100 for v in range(1500,8100,250)]
for fcuk in fcuk_values:
    try:
        params = get_conc_params(fcuk)
        row = {
            'fcuk': fcuk,
            'fc': params['fc'],
            'ft': params['ft'],
            'Ec': params['Ec'],
            'α1': params['α1'],
            'β1': params['β1'],
            'εcu': params['εcu'],
            'ε0': params['ε0']
        }
        data.append(row)
    except Exception as e:
        print(f"错误: C{fcuk} - {e}")

# 生成Markdown文件
md_content = f"""# 混凝土参数测试结果

**测试范围：** 15~80 MPa，间隔2.5 MPa  
**测试时间：** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**测试数量：** {len(data)} 个强度等级

## 参数说明

| 参数 | 说明 |
|------|------|
| fc | 混凝土轴心抗压强度设计值 (N/mm²) |
| ft | 混凝土轴心抗拉强度设计值 (N/mm²) |
| Ec | 混凝土弹性模量 (N/mm²) |
| α1 | 等效矩形应力图形系数 |
| β1 | 等效矩形受压区高度系数 |
| εcu | 混凝土极限压应变 |
| ε0 | 混凝土峰值应变 |

## 测试结果表

| 强度等级 | fc (N/mm²) | ft (N/mm²) | Ec (N/mm²) | α1 | β1 | εcu | ε0 |
|:---------:|:-----------:|:-----------:|:-----------:|:---:|:---:|:---:|:---:|
"""

# 添加数据行
for row in data:
    md_content += f"| C{row['fcuk']} | {row['fc']} | {row['ft']} | {row['Ec']} | {row['α1']} | {row['β1']} | {row['εcu']} | {row['ε0']} |\n"

# 添加统计信息
md_content += f"""
## 统计信息

- **强度范围：** C15 ~ C80
- **测试等级数：** {len(data)}

"""

# 保存到文件
output_dir = os.path.join(os.path.dirname(__file__), 'output')
os.makedirs(output_dir, exist_ok=True)

output_file = os.path.join(output_dir, 'concrete_params_test.md')
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(md_content)

print(f"测试完成！结果已保存到：{output_file}")
print(f"共测试 {len(data)} 个强度等级")
