"""
全面修复 PowerShell 编码损坏导致的中文字符问题
包括：错误 CJK 字符、缺失的引号、错误标点
"""
import os
import re

base = r'c:\Users\23665\Desktop\毕业设计\errorbook\mistskebook\app\controllers'

# ============================================================
# 每个文件的精确逐行修复
# 格式: { 文件名: [ (错误片段, 正确片段), ... ] }
# ============================================================

fixes = {
    'admin_controller.py': [
        # L2 docstring
        ('学习记彀', '学习记录'),
        # L3 docstring
        ('需覀admin_required（role=\'admin\' 皀JWT！', '需要admin_required（role=\'admin\' 的JWT）'),
        # L18 comment
        ('基本信恀+ 汇总统讀', '基本信息 + 汇总统计'),
        # L25 docstring (missing closing ")
        ('汇总统讀""', '汇总统计"""'),
        # L31 error msg (missing ")
        ('"用户不存在}), 404', '"用户不存在"}), 404'),
        # L71 docstring (missing ")
        ('错题列血""', '错题列表"""'),
        # L76 error msg (missing ")
        # already handled by the general "用户不存在" fix above - but need to handle duplicates
        # L123 docstring
        ('用户皀API', '用户的API'),
        # L136 comment
        ('脱敏处琀', '脱敏处理'),
        # L168 docstring (missing ")
        ('学习记彀""', '学习记录"""'),
        # L176 error msg (missing ")
        # already covered by general "用户不存在" pattern
    ],
    
    'auth_controller.py': [
        # L17 comment
        ('验权装饰噀', '验权装饰器'),
        # L87 docstring 
        ('帐号完全隔离！""', '帐号完全隔离）"""'),
        # L148 comment
        ('携帀role！', '携带role）'),
        # L176 docstring (missing ")
        ('管理员信恀""', '管理员信息"""'),
        # L183 comment
        ('表查诀', '表查询'),
        # L207 error msg (missing ")
        ('"用户不存在}), 404', '"用户不存在"}), 404'),
        # L278 error msg (missing ")
        ('新密砀}), 400', '新密码"}), 400'),
        # L301 comment
        ('管理接叀', '管理接口'),
        # L342 docstring (missing ")
        ('添加用戀""', '添加用户"""'),
        # L388 docstring (missing ")
        ('用户信恀""', '用户信息"""'),
        # L421 docstring (missing ")
        ('删除用戀""', '删除用户"""'),
        # L425 error msg (missing ")
        ('的账叀}), 400', '的账号"}), 400'),
        # L432 error msg (missing ")
        ('已删陀}), 200', '已删除"}), 200'),
        # L445 docstring
        ('管理员！""', '管理员）"""'),
        # L468 comment
        ('练习次敀', '练习次数'),
        # L476 comment
        ('每日数捀', '每日数据'),
        # L523 docstring (missing ")
        ('角艀""', '角色"""'),
        # L527 error msg (missing ")
        ('的角艀}), 400', '的角色"}), 400'),
        # L552 docstring
        ('启甀禁用', '启用/禁用'),
        # L556 error msg (missing ")
        ('状怀}), 400', '状态"}), 400'),
        # L565 - two inline strings missing closing "
        ('"已启甀 if user.is_active else "已禁甀', '"已启用" if user.is_active else "已禁用"'),
        # L575 error msg (missing ")
        ('状态失败}), 500', '状态失败"}), 500'),
    ],
    
    'config_controller.py': [
        # L22 error msg (missing ")
        ('"配置不存在}), 404', '"配置不存在"}), 404'),
        # L86 error msg (missing ") - same pattern
    ],
    
    'learning_controller.py': [
        # L77 error msg (missing ")
        ('"学习进度不存在}), 404', '"学习进度不存在"}), 404'),
        # L189 docstring (missing ")
        ('学习活劀""', '学习活动"""'),
        # L204 error msg (missing ")
        ('活动失败}), 500', '活动失败"}), 500'),
    ],
    
    'mistake_controller.py': [
        # L38 error msg (missing ")
        ('不能为穀}), 400', '不能为空"}), 400'),
        # L131 error msg (missing ")
        ('"错题不存在}), 404', '"错题不存在"}), 404'),
        # L360 docstring (missing ")
        ('统计数捀""', '统计数据"""'),
    ],
    
    'ocr_controller.py': [
        # L17 comment
        ('作一fallback！', '作为fallback）'),
        # L22-23 docstring
        ('激洀API 配置，覆盀.env 默认值、\n    如果未登录或用户无配置，退囀.env 默认、""',
         '激活API 配置，覆盖.env 默认值。\n    如果未登录或用户无配置，退回.env 默认。"""'),
        # L64 error msg (missing ")
        ('名为穀}), 400', '名为空"}), 400'),
        # L96 error msg (missing ")
        ('裁剪区埀}), 400', '裁剪区域"}), 400'),
    ],
    
    'recommendation_controller.py': [
        # L14 docstring (missing ")
        ('错颀""', '错题"""'),
        # L83 docstring (missing ")
        ('推荀""', '推荐"""'),
        # L106 error msg (missing ")
        ('推荐失败}), 500', '推荐失败"}), 500'),
        # L109 docstring (missing ")
        ('智能推荀""', '智能推荐"""'),
        # L135 docstring
        ('追満易混淀薄弱簇', '追溯、易混淆、薄弱簇'),
    ],
    
    'tag_controller.py': [
        # L74 docstring (missing ")
        ('层级结构）""', '层级结构）"""'),
        # L83 error msg (missing ")
        ('标签树失败}), 500', '标签树失败"}), 500'),
        # L101 error msg (missing ")
        ('父标签失败}), 500', '父标签失败"}), 500'),
        # L114 error msg (missing ")
        ('"标签不存在}), 404', '"标签不存在"}), 404'),
        # L193 error msg (missing ")
        ('个标签,', '个标签",'),
    ],
}

# ============================================================
# 执行修复
# ============================================================

total_fixes = 0
for fn, fix_list in fixes.items():
    fp = os.path.join(base, fn)
    if not os.path.exists(fp):
        print(f"SKIP {fn}: file not found")
        continue
    
    with open(fp, 'r', encoding='utf-8') as f:
        text = f.read()
    
    file_fixes = 0
    for wrong, right in fix_list:
        count = text.count(wrong)
        if count > 0:
            text = text.replace(wrong, right)
            file_fixes += count
            # print(f"  {fn}: '{wrong[:30]}' → '{right[:30]}' ({count}x)")
        else:
            # Check if already fixed
            if right in text:
                pass  # Already correct
            else:
                print(f"  WARN {fn}: pattern not found: '{wrong[:50]}'")
    
    if file_fixes > 0:
        with open(fp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        total_fixes += file_fixes
        print(f"{fn}: {file_fixes} fixes applied")
    else:
        print(f"{fn}: no fixes needed (already correct?)")

print(f"\n=== Total: {total_fixes} fixes applied ===")

# ============================================================
# 验证：检查是否还有明显的损坏痕迹
# ============================================================
print("\n--- Post-fix verification ---")

issues_found = 0
for fn in os.listdir(base):
    if not fn.endswith('.py'):
        continue
    fp = os.path.join(base, fn)
    with open(fp, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    for i, line in enumerate(lines, 1):
        s = line.rstrip()
        
        # Check 1: Rare CJK chars (likely corrupted)
        for c in s:
            cp = ord(c)
            if 0x4E00 <= cp <= 0x9FFF and (cp & 0x3F) == 0:
                # Filter out common chars that happen to match
                if c in '一所最需退激怀础':
                    continue
                print(f"  SUSPICIOUS {fn}:{i}: U+{cp:04X} ({c}) in: {s[:80]}")
                issues_found += 1
        
        # Check 2: Unclosed string in error responses
        # Pattern: "error": "...}) without closing "
        m = re.search(r'"error":\s*"[^"]*[^"\\]\}\)', s)
        if m:
            print(f"  UNCLOSED_STR {fn}:{i}: {s.strip()[:80]}")
            issues_found += 1
        
        # Check 3: Docstrings with only 2 closing quotes
        stripped = s.strip()
        if stripped.startswith('"""') and stripped.endswith('""') and not stripped.endswith('"""'):
            if len(stripped) > 5:  # Not just '""""""'
                print(f"  DOCSTRING {fn}:{i}: {s.strip()[:80]}")
                issues_found += 1

if issues_found == 0:
    print("No issues found! All files look clean.")
else:
    print(f"\n{issues_found} potential issues remaining.")
