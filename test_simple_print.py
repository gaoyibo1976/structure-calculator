#!/usr/bin/env python3
"""
简单的打印测试脚本
"""

print("Hello from Python!")
print("Testing basic Python functionality...")

# 尝试导入内置模块
try:
    import math
    print("✓ Successfully imported math module")
    print(f"Math pi value: {math.pi}")
except Exception as e:
    print(f"✗ Failed to import math module: {e}")

# 尝试导入 pip
try:
    import pip
    print("✓ Successfully imported pip module")
    print(f"Pip version: {pip.__version__}")
except Exception as e:
    print(f"✗ Failed to import pip module: {e}")

print("\nBasic test completed!")
