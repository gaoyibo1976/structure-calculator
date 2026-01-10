import os

fpath = r'd:\My Python\结构计算程序\concrete\core\beam_rect_fc.py'
with open(fpath, 'r', encoding='utf-8') as f:
    lines = f.readlines()
    
for i, line in enumerate(lines):
    if 'project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))' in line:
        # 这一行有5个右括号，需要改为4个
        lines[i] = "    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
        print(f"Fixed line {i+1}")
        break

with open(fpath, 'w', encoding='utf-8') as f:
    f.writelines(lines)
print('Done!')
