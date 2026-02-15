"""
验证 UI 修复
"""

import sys
sys.path.insert(0, 'src')

def test_ui_import():
    """测试 UI 模块导入"""
    try:
        from lit_metrics.ui import app
        print("[OK] UI 模块导入成功")
        return True
    except Exception as e:
        print(f"[FAIL] UI 模块导入失败: {e}")
        return False

def test_home_page_function():
    """测试 _render_home_page 函数"""
    try:
        from lit_metrics.ui import app
        # 检查函数存在
        assert hasattr(app, '_render_home_page'), "_render_home_page 函数不存在"
        print("[OK] _render_home_page 函数存在")
        return True
    except Exception as e:
        print(f"[FAIL] _render_home_page 检查失败: {e}")
        return False

def test_main_function():
    """测试 main 函数"""
    try:
        from lit_metrics.ui import app
        assert hasattr(app, 'main'), "main 函数不存在"
        print("[OK] main 函数存在")
        return True
    except Exception as e:
        print(f"[FAIL] main 函数检查失败: {e}")
        return False

def test_col_structure():
    """测试列结构"""
    try:
        # 读取文件并检查列定义
        with open('src/lit_metrics/ui/app.py', 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查 col1, col2 定义
        assert 'col1, col2 = st.columns' in content, "col1, col2 未定义"
        print("[OK] col1, col2 定义存在")

        # 检查 tab1, tab2, tab3 定义
        assert 'tab1, tab2, tab3 = st.tabs' in content, "tabs 未定义"
        print("[OK] tab1, tab2, tab3 定义存在")

        return True
    except Exception as e:
        print(f"[FAIL] 列结构检查失败: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("UI 修复验证")
    print("=" * 50)

    results = [
        test_ui_import(),
        test_home_page_function(),
        test_main_function(),
        test_col_structure()
    ]

    print("\n" + "=" * 50)
    passed = sum(results)
    total = len(results)
    print(f"结果: {passed}/{total} 通过")

    if passed == total:
        print("[SUCCESS] 所有检查通过！")
        print("\n可以启动应用:")
        print("  streamlit run src/lit_metrics/ui/app.py")
    else:
        print("[FAIL] 部分检查失败，请查看错误信息")
