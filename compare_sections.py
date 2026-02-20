"""
对比JGT380和GBT50018两个标准中相同截面的数据
"""
from steel.data import (
    JGT380_INWARD_LIPPED_CHANNEL_DATA,
    GBT50018_INWARD_LIPPED_CHANNEL_DATA,
    get_all_section_names
)


def compare_section_data():
    """
    对比JGT380和GBT50018两个标准中相同截面的数据
    """
    jgt380_names = set(get_all_section_names(standard='JGT380'))
    gbt50018_names = set(get_all_section_names(standard='GBT50018'))
    
    common_names = jgt380_names & gbt50018_names
    
    print("=" * 120)
    print("JGT380 和 GBT50018 两个标准中相同截面的数据对比")
    print("=" * 120)
    print("\nJGT380标准截面数量: {}".format(len(jgt380_names)))
    print("GBT50018标准截面数量: {}".format(len(gbt50018_names)))
    print("两个标准相同的截面数量: {}".format(len(common_names)))
    
    if not common_names:
        print("\n两个标准中没有相同名称的截面")
        return
    
    print("\n相同截面列表: {}".format(sorted(list(common_names))))
    print("\n" + "=" * 120)
    print("详细对比：")
    print("=" * 120)
    
    for section_name in sorted(list(common_names)):
        print("\n" + "=" * 120)
        print("截面: {}".format(section_name))
        print("=" * 120)
        
        jgt380_data = JGT380_INWARD_LIPPED_CHANNEL_DATA[section_name]
        gbt50018_data = GBT50018_INWARD_LIPPED_CHANNEL_DATA[section_name]
        
        print("\n{:<10} {:<15} {:<15} {:<15} {:<15}".format("参数", "JGT380", "GBT50018", "差异", "差异百分比"))
        print("-" * 70)
        
        for key in sorted(jgt380_data.keys()):
            if key in gbt50018_data:
                jgt380_val = jgt380_data[key]
                gbt50018_val = gbt50018_data[key]
                if isinstance(jgt380_val, (int, float)):
                    diff = gbt50018_val - jgt380_val
                    if abs(jgt380_val) > 0.0001:
                        diff_percent = (diff / jgt380_val) * 100
                    else:
                        diff_percent = 0
                else:
                    diff = "-"
                    diff_percent = "-"
                
                if isinstance(jgt380_val, float):
                    jgt380_str = "{:.4f}".format(jgt380_val)
                else:
                    jgt380_str = str(jgt380_val)
                
                if isinstance(gbt50018_val, float):
                    gbt50018_str = "{:.4f}".format(gbt50018_val)
                else:
                    gbt50018_str = str(gbt50018_val)
                
                if isinstance(diff, (int, float)):
                    diff_str = "{:.4f}".format(diff)
                else:
                    diff_str = diff
                
                if isinstance(diff_percent, (int, float)):
                    diff_percent_str = "{:.2f}%".format(diff_percent)
                else:
                    diff_percent_str = diff_percent
                
                has_diff = False
                if isinstance(diff, (int, float)):
                    if abs(diff) > 0.0001:
                        has_diff = True
                
                if has_diff:
                    print("{:<10} {:<15} {:<15} {:<15} {:<15} *".format(key, jgt380_str, gbt50018_str, diff_str, diff_percent_str))
                else:
                    print("{:<10} {:<15} {:<15} {:<15} {:<15}".format(key, jgt380_str, gbt50018_str, diff_str, diff_percent_str))
    
    print("\n" + "=" * 120)
    print("对比完成")
    print("=" * 120)


if __name__ == "__main__":
    compare_section_data()
