"""
创建完整的 inward_lipped_channel_data.py 文件
统一名称格式
"""
import re
from jgt380_data import JGT380_TEMP_DATA

def normalize_section_name(name):
    """
    将截面名称格式统一
    例如：C200×70×20×2.50 → C200×70×20×2.5
    """
    return re.sub(r'×(\d+)\.(\d)0\b', r'×\1.\2', name)

def normalize_dict(data_dict):
    """
    统一字典中所有键的格式
    """
    new_dict = {}
    for key, value in data_dict.items():
        new_key = normalize_section_name(key)
        new_dict[new_key] = value
    return new_dict

# 统一 JGT380 数据的名称格式
normalized_jgt380 = normalize_dict(JGT380_TEMP_DATA)

# GBT50018 数据
GBT50018_DATA = {
    "C80×40×15×2.0": {
        "h": 80, "b": 40, "a": 15, "t": 2.0,
        "A": 3.47, "q": 2.72, "x0": 1.452,
        "Ix": 34.16, "ix": 3.14, "Wx": 8.54,
        "Iy": 7.79, "iy": 1.50, "Wymax": 5.36, "Wymin": 3.06,
        "Iy1": 15.10, "e0": 3.36, "It": 0.0462, "Iw": 112.90,
        "k": 0.0126, "Ww1": 16.03, "Ww2": 15.74
    },
    "C100×50×15×2.5": {
        "h": 100, "b": 50, "a": 15, "t": 2.5,
        "A": 5.23, "q": 4.11, "x0": 1.706,
        "Ix": 81.34, "ix": 3.94, "Wx": 16.27,
        "Iy": 17.19, "iy": 1.81, "Wymax": 10.08, "Wymin": 5.22,
        "Iy1": 32.41, "e0": 3.94, "It": 0.1090, "Iw": 352.80,
        "k": 0.0109, "Ww1": 34.47, "Ww2": 29.41
    },
    "C120×50×20×2.5": {
        "h": 120, "b": 50, "a": 20, "t": 2.5,
        "A": 5.98, "q": 4.70, "x0": 1.706,
        "Ix": 129.40, "ix": 4.65, "Wx": 21.57,
        "Iy": 20.96, "iy": 1.87, "Wymax": 12.28, "Wymin": 6.36,
        "Iy1": 38.36, "e0": 4.03, "It": 0.1246, "Iw": 660.90,
        "k": 0.0085, "Ww1": 51.04, "Ww2": 48.36
    },
    "C120×60×20×3.0": {
        "h": 120, "b": 60, "a": 20, "t": 3.0,
        "A": 7.65, "q": 6.01, "x0": 2.106,
        "Ix": 170.68, "ix": 4.72, "Wx": 28.45,
        "Iy": 37.36, "iy": 2.21, "Wymax": 17.74, "Wymin": 9.59,
        "Iy1": 71.31, "e0": 4.87, "It": 0.2296, "Iw": 1153.20,
        "k": 0.0087, "Ww1": 75.68, "Ww2": 68.84
    },
    "C140×50×20×2.0": {
        "h": 140, "b": 50, "a": 20, "t": 2.0,
        "A": 5.27, "q": 4.14, "x0": 1.590,
        "Ix": 154.03, "ix": 5.41, "Wx": 22.00,
        "Iy": 18.56, "iy": 1.88, "Wymax": 11.68, "Wymin": 5.44,
        "Iy1": 31.86, "e0": 3.87, "It": 0.0703, "Iw": 794.79,
        "k": 0.0058, "Ww1": 51.44, "Ww2": 52.22
    },
    "C140×50×20×2.2": {
        "h": 140, "b": 50, "a": 20, "t": 2.2,
        "A": 5.76, "q": 4.52, "x0": 1.590,
        "Ix": 167.40, "ix": 5.39, "Wx": 23.91,
        "Iy": 20.03, "iy": 1.87, "Wymax": 12.62, "Wymin": 5.87,
        "Iy1": 34.53, "e0": 3.84, "It": 0.0929, "Iw": 852.46,
        "k": 0.0065, "Ww1": 55.98, "Ww2": 56.84
    },
    "C140×50×20×2.5": {
        "h": 140, "b": 50, "a": 20, "t": 2.5,
        "A": 6.48, "q": 5.09, "x0": 1.580,
        "Ix": 186.78, "ix": 5.39, "Wx": 26.68,
        "Iy": 22.11, "iy": 1.85, "Wymax": 13.96, "Wymin": 6.47,
        "Iy1": 38.38, "e0": 3.80, "It": 0.1351, "Iw": 931.89,
        "k": 0.0075, "Ww1": 62.56, "Ww2": 63.56
    },
    "C140×60×20×3.0": {
        "h": 140, "b": 60, "a": 20, "t": 3.0,
        "A": 8.25, "q": 6.48, "x0": 1.964,
        "Ix": 245.42, "ix": 5.45, "Wx": 35.06,
        "Iy": 39.49, "iy": 2.19, "Wymax": 20.11, "Wymin": 9.79,
        "Iy1": 71.33, "e0": 4.61, "It": 0.2476, "Iw": 1589.80,
        "k": 0.0078, "Ww1": 92.69, "Ww2": 79.00
    },
    "C160×60×20×2.0": {
        "h": 160, "b": 60, "a": 20, "t": 2.0,
        "A": 6.07, "q": 4.76, "x0": 1.850,
        "Ix": 236.59, "ix": 6.24, "Wx": 29.57,
        "Iy": 29.99, "iy": 2.22, "Wymax": 16.19, "Wymin": 7.23,
        "Iy1": 50.83, "e0": 4.52, "It": 0.0809, "Iw": 1596.28,
        "k": 0.0044, "Ww1": 76.92, "Ww2": 71.30
    },
    "C160×60×20×2.2": {
        "h": 160, "b": 60, "a": 20, "t": 2.2,
        "A": 6.64, "q": 5.21, "x0": 1.850,
        "Ix": 257.57, "ix": 6.23, "Wx": 32.20,
        "Iy": 32.45, "iy": 2.21, "Wymax": 17.53, "Wymin": 7.82,
        "Iy1": 55.19, "e0": 4.50, "It": 0.1071, "Iw": 1717.82,
        "k": 0.0049, "Ww1": 83.82, "Ww2": 77.55
    },
    "C160×60×20×2.5": {
        "h": 160, "b": 60, "a": 20, "t": 2.5,
        "A": 7.48, "q": 5.87, "x0": 1.850,
        "Ix": 288.13, "ix": 6.21, "Wx": 36.02,
        "Iy": 35.96, "iy": 2.19, "Wymax": 19.47, "Wymin": 8.66,
        "Iy1": 61.49, "e0": 4.45, "It": 0.1559, "Iw": 1887.71,
        "k": 0.0056, "Ww1": 93.87, "Ww2": 86.63
    },
    "C160×70×20×3.0": {
        "h": 160, "b": 70, "a": 20, "t": 3.0,
        "A": 9.45, "q": 7.42, "x0": 2.224,
        "Ix": 373.64, "ix": 6.29, "Wx": 46.71,
        "Iy": 60.42, "iy": 2.53, "Wymax": 27.17, "Wymin": 12.65,
        "Iy1": 107.20, "e0": 5.25, "It": 0.2836, "Iw": 3070.50,
        "k": 0.0060, "Ww1": 135.49, "Ww2": 109.92
    },
    "C180×70×20×2.0": {
        "h": 180, "b": 70, "a": 20, "t": 2.0,
        "A": 6.87, "q": 5.39, "x0": 2.110,
        "Ix": 343.93, "ix": 7.08, "Wx": 38.21,
        "Iy": 45.18, "iy": 2.57, "Wymax": 21.37, "Wymin": 9.25,
        "Iy1": 75.87, "e0": 5.17, "It": 0.0916, "Iw": 2934.34,
        "k": 0.0035, "Ww1": 109.50, "Ww2": 95.22
    },
    "C180×70×20×2.2": {
        "h": 180, "b": 70, "a": 20, "t": 2.2,
        "A": 7.52, "q": 5.90, "x0": 2.110,
        "Ix": 374.90, "ix": 7.06, "Wx": 41.66,
        "Iy": 48.97, "iy": 2.56, "Wymax": 23.19, "Wymin": 10.02,
        "Iy1": 82.49, "e0": 5.14, "It": 0.1213, "Iw": 3165.62,
        "k": 0.0038, "Ww1": 119.44, "Ww2": 103.58
    },
    "C180×70×20×2.5": {
        "h": 180, "b": 70, "a": 20, "t": 2.5,
        "A": 8.48, "q": 6.66, "x0": 2.110,
        "Ix": 420.20, "ix": 7.04, "Wx": 46.69,
        "Iy": 54.42, "iy": 2.54, "Wymax": 25.82, "Wymin": 11.12,
        "Iy1": 92.08, "e0": 5.10, "It": 0.1767, "Iw": 3492.15,
        "k": 0.0044, "Ww1": 133.99, "Ww2": 115.73
    },
    "C200×70×20×2.0": {
        "h": 200, "b": 70, "a": 20, "t": 2.0,
        "A": 7.27, "q": 5.71, "x0": 2.000,
        "Ix": 440.04, "ix": 7.78, "Wx": 44.00,
        "Iy": 46.71, "iy": 2.54, "Wymax": 23.32, "Wymin": 9.35,
        "Iy1": 75.88, "e0": 4.96, "It": 0.0969, "Iw": 3672.33,
        "k": 0.0032, "Ww1": 126.74, "Ww2": 106.15
    },
    "C200×70×20×2.2": {
        "h": 200, "b": 70, "a": 20, "t": 2.2,
        "A": 7.96, "q": 6.25, "x0": 2.000,
        "Ix": 479.87, "ix": 7.77, "Wx": 47.99,
        "Iy": 50.64, "iy": 2.52, "Wymax": 25.31, "Wymin": 10.13,
        "Iy1": 82.49, "e0": 4.93, "It": 0.1284, "Iw": 3963.82,
        "k": 0.0035, "Ww1": 138.26, "Ww2": 115.74
    },
    "C200×70×20×2.5": {
        "h": 200, "b": 70, "a": 20, "t": 2.5,
        "A": 8.98, "q": 7.05, "x0": 2.000,
        "Ix": 538.21, "ix": 7.74, "Wx": 53.82,
        "Iy": 56.27, "iy": 2.50, "Wymax": 28.18, "Wymin": 11.25,
        "Iy1": 92.10, "e0": 4.89, "It": 0.1903, "Iw": 4384.69,
        "k": 0.0040, "Ww1": 154.90, "Ww2": 129.21
    }
}

# 生成新的文件内容
file_content = '''"""
冷弯内卷边槽钢规格及截面特性数据
包含两个标准的数据：
- JGT 380-2012 建筑结构用冷弯薄壁型钢
- GBT 50018-2025 冷弯型钢结构技术标准
"""

JGT380_INWARD_LIPPED_CHANNEL_DATA = {
'''

# 添加 JGT380 数据
for key in sorted(normalized_jgt380.keys()):
    value = normalized_jgt380[key]
    file_content += f'    "{key}": {{\n'
    file_content += f'        "h": {value["h"]}, "b": {value["b"]}, "a": {value["a"]}, "t": {value["t"]},\n'
    file_content += f'        "A": {value["A"]}, "q": {value["q"]}, "x0": {value["x0"]},\n'
    file_content += f'        "Ix": {value["Ix"]}, "ix": {value["ix"]}, "Wx": {value["Wx"]},\n'
    file_content += f'        "Iy": {value["Iy"]}, "iy": {value["iy"]}, "Wymax": {value["Wymax"]}, "Wymin": {value["Wymin"]},\n'
    file_content += f'        "Iy1": {value["Iy1"]}, "e0": {value["e0"]}, "It": {value["It"]}, "Iw": {value["Iw"]},\n'
    file_content += f'        "k": {value["k"]}, "Ww1": {value["Ww1"]}, "Ww2": {value["Ww2"]}\n'
    file_content += '    },\n'

file_content = file_content.rstrip(',\n') + '\n}\n\n'

# 添加 GBT50018 数据
file_content += 'GBT50018_INWARD_LIPPED_CHANNEL_DATA = {\n'

for key in sorted(GBT50018_DATA.keys()):
    value = GBT50018_DATA[key]
    file_content += f'    "{key}": {{\n'
    file_content += f'        "h": {value["h"]}, "b": {value["b"]}, "a": {value["a"]}, "t": {value["t"]},\n'
    file_content += f'        "A": {value["A"]}, "q": {value["q"]}, "x0": {value["x0"]},\n'
    file_content += f'        "Ix": {value["Ix"]}, "ix": {value["ix"]}, "Wx": {value["Wx"]},\n'
    file_content += f'        "Iy": {value["Iy"]}, "iy": {value["iy"]}, "Wymax": {value["Wymax"]}, "Wymin": {value["Wymin"]},\n'
    file_content += f'        "Iy1": {value["Iy1"]}, "e0": {value["e0"]}, "It": {value["It"]}, "Iw": {value["Iw"]},\n'
    file_content += f'        "k": {value["k"]}, "Ww1": {value["Ww1"]}, "Ww2": {value["Ww2"]}\n'
    file_content += '    },\n'

file_content = file_content.rstrip(',\n') + '\n}\n'

# 添加辅助函数
file_content += '''

def get_inward_lipped_channel_data(section_name, standard='GBT50018'):
    """获取指定规格的冷弯内卷边槽钢截面数据
    
    Args:
        section_name: 截面规格名称，例如 "C140×50×20×2.5"
        standard: 数据标准，可选值为 'GBT50018' 或 'JGT380'，默认为 'GBT50018'
    
    Returns:
        dict: 包含截面数据的字典，如果未找到返回 None
    """
    if standard == 'JGT380':
        return JGT380_INWARD_LIPPED_CHANNEL_DATA.get(section_name)
    else:
        return GBT50018_INWARD_LIPPED_CHANNEL_DATA.get(section_name)


def get_all_section_names(standard='GBT50018'):
    """获取所有冷弯内卷边槽钢的规格名称
    
    Args:
        standard: 数据标准，可选值为 'GBT50018' 或 'JGT380'，默认为 'GBT50018'
    
    Returns:
        list: 包含所有截面规格名称的列表
    """
    if standard == 'JGT380':
        return list(JGT380_INWARD_LIPPED_CHANNEL_DATA.keys())
    else:
        return list(GBT50018_INWARD_LIPPED_CHANNEL_DATA.keys())
'''

# 写入文件
with open(r"d:\My Python\结构计算程序\steel\data\inward_lipped_channel_data.py", "w", encoding="utf-8") as f:
    f.write(file_content)

print("成功创建完整的 inward_lipped_channel_data.py 文件！")
print(f"JGT380 数据规格数：{len(normalized_jgt380)}")
print(f"GBT50018 数据规格数：{len(GBT50018_DATA)}")

# 打印几个名称对比
print("\n名称格式对比示例：")
original_names = list(JGT380_TEMP_DATA.keys())
normalized_names = list(normalized_jgt380.keys())
for i in range(min(5, len(original_names))):
    print(f"  原名称：{original_names[i]}")
    print(f"  新名称：{normalized_names[i]}")
    print()
