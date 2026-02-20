
from common.load_combination import LoadCombination

lc = LoadCombination(D=10, L=5, S=3, Wp=2, Wn=2)
basic = lc.basic_2018()
print('基本组合示例：')
for item in basic['list'][:5]:
    print(f"  {item['expr']} = {item['val']}")

print('\n恒载有利的组合：')
for item in basic['list'][15:20]:
    print(f"  {item['expr']} = {item['val']}")
