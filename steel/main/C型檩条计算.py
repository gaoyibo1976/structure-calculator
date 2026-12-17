from math import log10
import sys
import os
import math

# 添加项目根目录到Python路径，确保能找到steel模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

PI = math.pi

q = 1.59    #檩条荷载设计值 (kN/m)
l0 = 6000   #檩条计算跨度 (m)
α = 5.71    #屋面坡度 (°)

qx = q * math.sin(α * PI / 180)    #x轴荷载 (kN/m)
qy = q * math.cos(α * PI / 180)    #y轴荷载 (kN/m)
Mx = qy * l0 ** 2 / 8    #x轴弯矩 (kN·m)
My = qx * l0 ** 2 / 8    #y轴弯矩 (kN·m)
