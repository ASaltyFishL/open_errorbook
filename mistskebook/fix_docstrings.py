"""Fix truncated triple-quote docstrings in auth_controller.py"""
import re

path = 'app/controllers/auth_controller.py'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

fixed = 0
for i, line in enumerate(lines):
    stripped = line.rstrip()
    # Match docstring-like patterns: 4+ spaces + """..."""" (only 2 closing quotes)
    # But NOT lines like: else ""  or strftime(...) else ""
    if (stripped.endswith('""') and 
        not stripped.endswith('"""') and 
        '"""' in stripped and 
        'else ""' not in stripped and
        'else""' not in stripped):
        lines[i] = line.rstrip() + '"\n'
        fixed += 1
        print(f'  Fixed L{i+1}: {stripped} -> {lines[i].rstrip()}')

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(lines)

print(f'\nFixed {fixed} truncated docstrings')

# Verify
import py_compile
try:
    py_compile.compile(path, doraise=True)
    print(f'Syntax check: OK')
except py_compile.PyCompileError as e:
    print(f'Syntax check: ERROR - {e}')
