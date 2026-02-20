"""
更新 inward_lipped_channel_data.py 文件
统一 JGT380 的截面名称格式
"""
import re
from pprint import pformat

def normalize_section_name(name):
    """
    将截面名称格式统一
    例如：C200×70×20×2.50 → C200×70×20×2.5
    """
    # 使用正则表达式匹配末尾的 ×x.yy 格式，转换为 ×x.y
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

def format_dict_for_python(data_dict, dict_name, indent=4):
    """
    将字典格式化为 Python 代码字符串
    """
    lines = []
    lines.append(f"{dict_name} = {{")
    
    for key, value in sorted(data_dict.items()):
        lines.append(f"{ ' ' * indent }\"{key}\": {{")
        
        # 格式化值字典，保持与原文件相同的字段顺序
        field_order = ['h', 'b', 'a', 't', 'A', 'q', 'x0', 'Ix', 'ix', 'Wx', 
                      'Iy', 'iy', 'Wymax', 'Wymin', 'Iy1', 'e0', 'It', 'Iw', 'k', 'Ww1', 'Ww2']
        
        # 按指定顺序排列字段
        sorted_fields = []
        for field in field_order:
            if field in value:
                sorted_fields.append((field, value[field]))
        
        # 添加剩余的字段（如果有）
        for field in value:
            if field not in [f[0] for f in sorted_fields]:
                sorted_fields.append((field, value[field]))
        
        # 格式化每一行
        field_lines = []
        for i, (field, val) in enumerate(sorted_fields):
            if isinstance(val, float):
                # 格式化浮点数，保持原文件的精度
                if val.is_integer():
                    val_str = f"{int(val)}"
                else:
                    # 根据原始值的精度格式化
                    str_val = str(val)
                    if '.' in str_val:
                        decimal_part = str_val.split('.')[1]
                        if len(decimal_part) <= 2:
                            val_str = f"{val}"
                        else:
                            val_str = f"{val:.4f}"
                    else:
                        val_str = f"{val}"
            else:
                val_str = f"{val}"
            
            if i < len(sorted_fields) - 1:
                field_lines.append(f"{ ' ' * (indent * 2) }\"{field}\": {val_str},")
            else:
                field_lines.append(f"{ ' ' * (indent * 2) }\"{field}\": {val_str}")
        
        lines.extend(field_lines)
        lines.append(f"{ ' ' * indent }}},")
    
    lines.append("}")
    return "\n".join(lines)

# 主函数
if __name__ == "__main__":
    # 导入现有数据
    from steel.data.inward_lipped_channel_data import JGT380_INWARD_LIPPED_CHANNEL_DATA, GBT50018_INWARD_LIPPED_CHANNEL_DATA
    
    # 统一 JGT380 数据的名称格式
    normalized_jgt380 = normalize_dict(JGT380_INWARD_LIPPED_CHANNEL_DATA)
    
    # 生成新的文件内容
    new_file_content = '''"""
冷弯内卷边槽钢规格及截面特性数据
包含两个标准的数据：
- JGT 380-2012 建筑结构用冷弯薄壁型钢
- GBT 50018-2025 冷弯型钢结构技术标准
"""

'''
    
    new_file_content += format_dict_for_python(normalized_jgt380, "JGT380_INWARD_LIPPED_CHANNEL_DATA")
    new_file_content += "\n\n"
    new_file_content += format_dict_for_python(GBT50018_INWARD_LIPPED_CHANNEL_DATA, "GBT50018_INWARD_LIPPED_CHANNEL_DATA")
    
    # 添加辅助函数
    new_file_content += '''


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
    
    # 写入新文件
    with open(r"d:\My Python\结构计算程序\steel\data\inward_lipped_channel_data.py", "w", encoding="utf-8") as f:
        f.write(new_file_content)
    
    print("成功更新 inward_lipped_channel_data.py 文件！")
    print(f"JGT380 数据规格数：{len(normalized_jgt380)}")
    print(f"GBT50018 数据规格数：{len(GBT50018_INWARD_LIPPED_CHANNEL_DATA)}")
    
    # 打印几个名称对比
    print("\n名称格式对比示例：")
    original_names = list(JGT380_INWARD_LIPPED_CHANNEL_DATA.keys())
    normalized_names = list(normalized_jgt380.keys())
    for i in range(min(5, len(original_names))):
        print(f"  原名称：{original_names[i]}")
        print(f"  新名称：{normalized_names[i]}")
        print()
