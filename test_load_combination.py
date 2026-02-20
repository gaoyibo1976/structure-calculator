"""
测试荷载组合模块
"""
from common.load_combination import LoadCombination

def test_basic_2018():
    """测试 2018 版基本组合"""
    print("=" * 60)
    print("测试 2018 版基本组合")
    print("=" * 60)
    
    # 创建一个测试用例
    lc = LoadCombination(
        D=100.0, L=50.0, S=30.0, Wp=40.0, Wn=20.0,
        Du=0.0, Mtn=0.0, Fl=0.0, Rf=0.0
    )
    
    result = lc.basic_2018()
    print(f"共 {len(result['list'])} 个组合")
    print(f"最大值: {result['max']['expr']} = {result['max']['val']}")
    print(f"最小值: {result['min']['expr']} = {result['min']['val']}")
    print()

def test_standard():
    """测试标准组合"""
    print("=" * 60)
    print("测试标准组合")
    print("=" * 60)
    
    lc = LoadCombination(
        D=100.0, L=50.0, S=30.0, Wp=40.0, Wn=20.0
    )
    
    result = lc.standard()
    print(f"共 {len(result['list'])} 个组合")
    print(f"最大值: {result['max']['expr']} = {result['max']['val']}")
    print(f"最小值: {result['min']['expr']} = {result['min']['val']}")
    print()

def test_quasi_permanent():
    """测试准永久组合"""
    print("=" * 60)
    print("测试准永久组合")
    print("=" * 60)
    
    lc = LoadCombination(
        D=100.0, L=50.0, S=30.0, Wp=40.0, Wn=20.0, Du=15.0
    )
    
    result = lc.quasi_permanent()
    print(f"共 {len(result['list'])} 个组合")
    for item in result['list']:
        print(f"{item['expr']} = {item['val']}")
    print()

def test_fire_combination():
    """测试抗火组合"""
    print("=" * 60)
    print("测试抗火组合")
    print("=" * 60)
    
    lc = LoadCombination(
        D=100.0, L=50.0, S=0.0, Wp=0.0, Wn=0.0
    )
    
    result = lc.fire_combination()
    print(f"{result['list'][0]['expr']} = {result['list'][0]['val']}")
    print()

if __name__ == "__main__":
    print("开始测试 LoadCombination 类...\n")
    
    test_basic_2018()
    test_standard()
    test_quasi_permanent()
    test_fire_combination()
    
    print("=" * 60)
    print("所有测试完成！")
    print("=" * 60)
