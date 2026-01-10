with open(r'd:\My Python\结构计算程序\concrete\core\beam_rect_fc.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
    for i, line in enumerate(lines):
        if 'project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))' in line:
            lines[i] = "    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
            print(f"Fixed line {i+1}")
            break
with open(r'd:\My Python\结构计算程序\concrete\core\beam_rect_fc.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)
print("Done!")
