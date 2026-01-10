with open(r'd:\My Python\结构计算程序\concrete\core\beam_rect_fc.py', 'r', encoding='utf-8') as f:
    content = f.read()
    # 替换5个右括号为4个
    old = 'project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))'
    new = 'project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))'
    content = content.replace(old, new)
with open(r'd:\My Python\结构计算程序\concrete\core\beam_rect_fc.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Fixed!")
