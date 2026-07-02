"""Fix encoding corruption in controller files caused by PowerShell Set-Content"""
import re
import py_compile

files = ['auth_controller.py', 'config_controller.py', 'mistake_controller.py']

for fn in files:
    path = f'app/controllers/{fn}'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix pattern: "error": "...中文字}) should be "error": "...中文字"})
    # The closing " before } was lost during corruption repair
    def fix_unclosed_string(match):
        full = match.group(0)
        # If error string doesn't end with " before }, add it
        inner = match.group(1)
        if not inner.endswith('"'):
            return f'"error": "{inner}"' + match.group(2)
        return full
    
    content = re.sub(
        r'"error":\s*"([^"]*[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef])(\}\))',
        fix_unclosed_string,
        content
    )
    
    # Also fix "message": patterns
    content = re.sub(
        r'"message":\s*"([^"]*[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef])(\}\))',
        fix_unclosed_string,
        content
    )
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f'Fixed: {fn}')

# Verify
print('\nVerification:')
for fn in files + ['recommendation_controller.py']:
    try:
        py_compile.compile(f'app/controllers/{fn}', doraise=True)
        print(f'  {fn}: OK')
    except py_compile.PyCompileError as e:
        print(f'  {fn}: ERROR')
        print(f'    {e}')
