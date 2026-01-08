from concrete.core.rebar_thickness import calc_core

def test_calc_core():
    """测试calc_core函数"""
    print("=== 测试calc_core函数 ===")
    
    # 测试1：梁底，单排钢筋
    print("\n测试1：梁底，单排钢筋 6d22")
    area1, as1 = calc_core("6d22", c=20, dv=10, sn=25, isbottom=True)
    print(f"面积：{area1:.1f}，as：{as1:.1f}")
    
    # 测试2：梁底，多排钢筋
    print("\n测试2：梁底，多排钢筋 9d25 3/3/3")
    area2, as2 = calc_core("9d25 3/3/3", c=20, dv=10, sn=25, isbottom=True)
    print(f"面积：{area2:.1f}，as：{as2:.1f}")
    
    # 测试3：梁顶，单排钢筋
    print("\n测试3：梁顶，单排钢筋 6d22")
    area3, as3 = calc_core("6d22", c=20, dv=10, sn=25, isbottom=False)
    print(f"面积：{area3:.1f}，as：{as3:.1f}")
    
    # 测试4：梁顶，多排钢筋
    print("\n测试4：梁顶，多排钢筋 9d25 3/3/3")
    area4, as4 = calc_core("9d25 3/3/3", c=20, dv=10, sn=25, isbottom=False)
    print(f"面积：{area4:.1f}，as：{as4:.1f}")
    
    # 验证：测试2和测试4的as值应该相同
    print("\n=== 验证 ===")
    print(f"测试2（梁底）的as值：{as2:.1f}")
    print(f"测试4（梁顶）的as值：{as4:.1f}")
    print(f"两者应该相同：{as2 == as4}")
    
    print("\n=== 测试结束 ===")

if __name__ == "__main__":
    test_calc_core()
