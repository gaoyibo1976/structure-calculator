import sys

try:
    exec(open('common/load_combination.py', 'r', encoding='utf-8').read())
    print("File loaded successfully!")
except Exception as e:
    import traceback
    traceback.print_exc()
