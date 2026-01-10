import sys
import os

# 添加项目根目录到sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))


from concrete.core.material_params import get_conc_params

print(get_conc_params(30))