import ast
import sys

try:
    with open('common/load_combination.py', 'r', encoding='utf-8') as f:
        content = f.read()
    ast.parse(content)
    print("Syntax check passed!")
except SyntaxError as e:
    print(f"Syntax error at line {e.lineno}: {e.msg}")
    print(f"Line content: {e.text}")
except Exception as e:
    print(f"Error: {e}")
