"""
统一截面名称格式脚本
将 JGT380 的截面名称从两位小数格式转换为一位小数格式（与 GBT50018 保持一致）
"""
import re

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

# 测试函数
if __name__ == "__main__":
    # 导入现有数据
    from jgt380_data import JGT380_TEMP_DATA
    
    print("原始名称示例：")
    for i, name in enumerate(list(JGT380_TEMP_DATA.keys())[:10]):
        print(f"  {i+1}. {name}")
    
    # 统一名称格式
    normalized_data = normalize_dict(JGT380_TEMP_DATA)
    
    print("\n统一后名称示例：")
    for i, name in enumerate(list(normalized_data.keys())[:10]):
        print(f"  {i+1}. {name}")
    
    print(f"\n共处理 {len(normalized_data)} 个截面")
