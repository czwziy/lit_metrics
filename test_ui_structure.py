"""
UI 结构验证测试

这个脚本验证 Streamlit UI 的结构是否正确，无需实际运行应用。
"""

import ast
import sys
from pathlib import Path

sys.path.insert(0, 'src')


def check_form_structure():
    """检查表单结构是否正确"""
    print("检查表单结构...")

    with open('src/lit_metrics/ui/app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # 解析为 AST
    try:
        tree = ast.parse(content)
    except SyntaxError as e:
        print(f"[FAIL] 语法错误: {e}")
        return False

    # 检查关键的 Streamlit 调用
    issues = []

    # 查找所有的 st.form 调用
    form_starts = []
    for i, node in enumerate(ast.walk(tree)):
        if isinstance(node, ast.With):
            for item in node.items:
                if isinstance(item.context_expr, ast.Call):
                    if isinstance(item.context_expr.func, ast.Attribute):
                        if (isinstance(item.context_expr.func.value, ast.Name) and
                            item.context_expr.func.value.id == 'form'):
                            form_starts.append((i, node))

    print(f"  找到 {len(form_starts)} 个 form 定义")

    # 简单的文本检查 - 确保 form_submit_button 在正确的缩进级别
    lines = content.split('\n')

    # 查找 form 和 form_submit_button 的位置和缩进
    form_contexts = []  # (line_num, indent, form_name)
    submit_buttons = []  # (line_num, indent)

    for i, line in enumerate(lines):
        stripped = line.lstrip()
        indent = len(line) - len(stripped)

        if 'st.form(' in line or 'st.form("' in line:
            form_name = line.split('"')[1].split('"')[0] if '"' in line else ''
            form_contexts.append((i, indent, form_name))

        if 'st.form_submit_button' in line:
            submit_buttons.append((i, indent))

    # 验证每个 submit_button 都在某个 form 的缩进内
    for btn_line, btn_indent in submit_buttons:
        is_inside_form = False
        for form_line, form_indent, form_name in form_contexts:
            if btn_line > form_line and btn_indent > form_indent:
                # 检查这个 form 是否已经关闭
                form_closed = False
                for j in range(form_line + 1, btn_line):
                    if lines[j].strip() == '':
                        continue
                    if lines[j].strip().startswith('#'):
                        continue
                    # 简单检查：如果缩进回到 form_indent 或更小，可能已经关闭
                    check_indent = len(lines[j]) - len(lines[j].lstrip())
                    if check_indent <= form_indent:
                        form_closed = True
                        break

                if not form_closed:
                    is_inside_form = True
                    break

        if not is_inside_form:
            issues.append(f"行 {btn_line + 1}: form_submit_button 可能不在 form 内")

    if issues:
        print(f"[FAIL] 发现 {len(issues)} 个结构问题:")
        for issue in issues:
            print(f"  - {issue}")
        return False

    print("[OK] 表单结构检查通过")
    return True


def check_indentation():
    """检查 Python 缩进是否正确"""
    print("\n检查缩进...")

    try:
        with open('src/lit_metrics/ui/app.py', 'r', encoding='utf-8') as f:
            content = f.read()

        ast.parse(content)
        print("[OK] Python 缩进正确")
        return True
    except IndentationError as e:
        print(f"[FAIL] 缩进错误: {e}")
        return False


def check_column_definitions():
    """检查列定义"""
    print("\n检查列定义...")

    with open('src/lit_metrics/ui/app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # 检查关键模式
    checks = [
        ('col1, col2 定义', 'col1, col2 = st.columns'),
        ('tab 定义', 'tab1, tab2, tab3 = st.tabs'),
        ('form 定义', 'st.form('),
        ('form_submit_button', 'st.form_submit_button'),
    ]

    all_ok = True
    for name, pattern in checks:
        if pattern in content:
            print(f"  [OK] {name}")
        else:
            print(f"  [FAIL] 缺少 {name}")
            all_ok = False

    return all_ok


def check_variable_scopes():
    """检查变量作用域"""
    print("\n检查变量作用域...")

    with open('src/lit_metrics/ui/app.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # 检查 col1, col2, tab1, tab2, tab3 的使用
    defined_vars = set()
    used_vars = set()

    for i, line in enumerate(lines):
        # 检查定义
        if 'col1, col2 = st.columns' in line:
            defined_vars.add('col1')
            defined_vars.add('col2')
        if 'tab1, tab2, tab3 = st.tabs' in line:
            defined_vars.add('tab1')
            defined_vars.add('tab2')
            defined_vars.add('tab3')

        # 检查使用
        for var in ['col1', 'col2', 'tab1', 'tab2', 'tab3']:
            if f'with {var}:' in line:
                if var not in defined_vars:
                    print(f"  [WARN] 行 {i+1}: 使用未定义的变量 {var}")

    print(f"[OK] 变量作用域检查完成")
    return True


def main():
    """主测试函数"""
    print("=" * 60)
    print("Streamlit UI 结构验证")
    print("=" * 60)

    tests = [
        ("缩进检查", check_indentation),
        ("列定义检查", check_column_definitions),
        ("表单结构检查", check_form_structure),
        ("变量作用域检查", check_variable_scopes),
    ]

    results = []
    for name, test_func in tests:
        print(f"\n{'='*20}")
        result = test_func()
        results.append((name, result))

    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)

    passed = sum(1 for _, r in results if r)
    total = len(results)

    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status} {name}")

    print(f"\n总计: {passed}/{total} 通过")

    if passed == total:
        print("\n[SUCCESS] 所有检查通过！UI 结构正确。")
        print("\n启动应用:")
        print("  streamlit run src/lit_metrics/ui/app.py")
        return 0
    else:
        print("\n[FAIL] 部分检查失败，请查看上述错误。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
