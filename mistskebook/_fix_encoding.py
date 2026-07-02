"""修复 PowerShell Set-Content 导致的 UTF-8 编码损坏"""
import os

base = r'c:\Users\23665\Desktop\毕业设计\errorbook\mistskebook\app\controllers'
all_files = [f for f in os.listdir(base) if f.endswith('.py')]

# 被自动修复错误选中的字符 → 正确字符
char_fixes = {
    '\u8d00': '\u8d25',   # 贀 → 败
    '\u5700': '\u5728',   # 圀 → 在
    '\u7b40': '\u7b7e',   # 筀 → 签
}

# 上下文相关的字符串替换
string_fixes = {
    '结构\uff01': '结构\uff09',   # 结构！→ 结构）
    'null\u2010': 'null"',         # null‐ → null"
}

total = 0
for fn in all_files:
    fp = os.path.join(base, fn)
    with open(fp, 'r', encoding='utf-8') as f:
        text = f.read()
    
    new_text = text
    fixes = 0
    
    for wrong, right in char_fixes.items():
        c = new_text.count(wrong)
        if c:
            new_text = new_text.replace(wrong, right)
            fixes += c
    
    for wrong, right in string_fixes.items():
        c = new_text.count(wrong)
        if c:
            new_text = new_text.replace(wrong, right)
            fixes += c
    
    if fixes:
        with open(fp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(new_text)
        total += fixes
        print(f'{fn}: {fixes} fixes')

print(f'\nTotal: {total} fixes applied')

# Final verification
print('\n--- Verification: lines with Chinese ---')
for fn in all_files:
    fp = os.path.join(base, fn)
    with open(fp, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            s = line.rstrip()
            if any('\u4e00' <= c <= '\u9fff' or '\uff00' <= c <= '\uffef' for c in s):
                # Check for suspicious rare chars
                for c in s:
                    if '\u4e00' <= c <= '\u9fff' and (ord(c) & 0x3F) == 0:
                        print(f'  WARN {fn}:{i}: U+{ord(c):04X} ({c}) -> {s[:70]}')
