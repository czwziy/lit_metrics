"""
lit_metrics Streamlit 应用主入口。

启动方式:
    streamlit run src/lit_metrics/ui/app.py
    或
    python -m streamlit run src/lit_metrics/ui/app.py
"""

import os
import sys
from pathlib import Path

import streamlit as st

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from lit_metrics.core import Project, get_global_config, LoggerMixin


def main():
    """主应用入口。"""
    # Page configuration
    st.set_page_config(
        page_title="lit_metrics - 文献计量分析",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Initialize session state
    _init_session_state()

    # Render sidebar
    _render_sidebar()

    # Render main content
    _render_main_content()


def _init_session_state():
    """初始化 session state。"""
    if "current_project" not in st.session_state:
        st.session_state.current_project = None

    if "page" not in st.session_state:
        st.session_state.page = "home"

    if "global_config" not in st.session_state:
        try:
            st.session_state.global_config = get_global_config()
        except Exception as e:
            st.session_state.global_config = None


def _render_sidebar():
    """渲染侧边栏。"""
    with st.sidebar:
        st.title("📚 lit_metrics")
        st.divider()

        # 当前项目信息
        if st.session_state.current_project:
            project = st.session_state.current_project
            st.subheader(f"📁 {project.name}")

            # 工作流进度
            stage = project.get_stage()
            stages = {
                "import": "📥 导入",
                "dedup": "🔍 去重",
                "screen": "🤖 筛选",
                "analyze": "📊 分析"
            }

            st.caption("工作流进度:")
            for s_key, s_label in stages.items():
                if s_key == stage:
                    st.success(f"● {s_label}")
                else:
                    st.caption(f"○ {s_label}")

            st.divider()

        # 导航菜单（根据项目状态动态显示）
        if st.session_state.current_project:
            _render_project_navigation()
        else:
            st.info("👈 请先打开或创建项目")

        st.divider()

        # 系统信息
        with st.expander("ℹ️ 系统信息"):
            if st.session_state.global_config:
                config = st.session_state.global_config
                st.text(f"LLM 提供商: {len(config.llm_providers)}")
                st.text(f"最近项目: {len(config.ui_recent_projects)}")


def _render_project_navigation():
    """渲染项目导航（动态显示可用功能）。"""
    project = st.session_state.current_project
    stage = project.get_stage()

    st.subheader("功能导航")

    # 导入页面
    if stage == "import":
        if st.button("📥 导入数据", use_container_width=True):
            st.session_state.page = "import"
            st.rerun()

    # 去重页面
    if stage in ["import", "dedup"]:
        if st.button("🔍 智能去重", use_container_width=True):
            st.session_state.page = "dedup"
            st.rerun()

    # 筛选页面
    if stage in ["dedup", "screen"]:
        if st.button("🤖 AI 筛选", use_container_width=True):
            st.session_state.page = "screen"
            st.rerun()

    # 分析页面
    if stage in ["screen", "analyze"]:
        if st.button("📊 数据分析", use_container_width=True):
            st.session_state.page = "analyze"
            st.rerun()

    st.divider()

    # 项目管理
    if st.button("📁 切换项目"):
        st.session_state.current_project = None
        st.session_state.page = "home"
        st.rerun()

    if st.button("🔄 重新加载"):
        project._load_config()
        st.rerun()


def _render_main_content():
    """渲染主内容区域。"""
    if not st.session_state.current_project:
        _render_home_page()
    else:
        page = st.session_state.page

        if page == "home":
            _render_project_home()
        elif page == "import":
            _render_import_page()
        elif page == "dedup":
            _render_dedup_page()
        elif page == "screen":
            _render_screen_page()
        elif page == "analyze":
            _render_analyze_page()
        else:
            _render_project_home()


def _render_home_page():
    """渲染 Home 页面（打开项目）。"""
    st.title("🏠 欢迎使用 lit_metrics")
    st.caption("专业的文献计量分析工具")

    st.divider()

    # 主布局：左侧功能，右侧说明
    col1, col2 = st.columns([2, 1])

    # Tab 1: 打开项目, Tab 2: 创建项目, Tab 3: 最近项目
    with col1:
        tab1, tab2, tab3 = st.tabs(["📂 打开项目", "✨ 创建项目", "📋 最近项目"])

        # Tab 1: 打开项目
        with tab1:
            st.subheader("打开现有项目")

            # 使用不同的 key 避免冲突
            if "open_path_input" not in st.session_state:
                st.session_state.open_path_input = ""

            project_path = st.text_input(
                "项目文件夹路径",
                value=st.session_state.open_path_input,
                placeholder="例如: C:/Projects/my_research 或 ./my_research",
                help="输入包含 lit_project.toml 的文件夹路径",
                key="open_path_input_widget"
            )

            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("📂 打开项目", type="primary", key="btn_open"):
                    if project_path and project_path.strip():
                        try:
                            project = Project.open_folder(project_path.strip(), auto_init=True)
                            st.session_state.current_project = project
                            st.success(f"[OK] 已打开项目: {project.name}")
                            st.rerun()
                        except FileNotFoundError as e:
                            st.error(f"[错误] 项目不存在: {e}")
                            st.info("提示: 请切换到 '创建项目' 标签创建新项目")
                        except Exception as e:
                            st.error(f"[错误] 打开项目失败: {e}")
                            st.exception(e)
                    else:
                        st.warning("请输入项目路径")

            with col_b:
                # 示例路径 - 使用不同的方式设置值
                if st.button("使用示例路径", key="btn_example"):
                    example_path = str(Path.cwd() / "example_project")
                    st.session_state.open_path_input = example_path
                    st.rerun()

            st.info("💡 提示: 如果项目不存在，系统会自动初始化")

        # Tab 2: 创建项目
        with tab2:
            st.subheader("创建新项目")

            with st.form("create_project_form"):
                new_project_path = st.text_input(
                    "项目文件夹路径 *",
                    placeholder="例如: C:/Projects/my_research",
                    help="项目将在此文件夹中创建，文件夹名称即为项目名称"
                )

                st.write("**项目信息（可选）**")

                col_a, col_b = st.columns(2)
                with col_a:
                    description = st.text_input(
                        "项目描述",
                        placeholder="简要描述项目内容",
                        help="例如: 护理工程领域的文献计量分析"
                    )
                with col_b:
                    topic = st.text_input(
                        "研究主题",
                        placeholder="研究主题",
                        help="例如: 护理工程"
                    )

                objective = st.text_area(
                    "研究目标",
                    placeholder="研究目标和范围",
                    help="例如: 分析护理工程领域的文献发展趋势",
                    height=80
                )

                submitted = st.form_submit_button("✨ 创建项目", type="primary")

                if submitted:
                    if new_project_path and new_project_path.strip():
                        try:
                            path = Path(new_project_path.strip()).resolve()

                            # 检查父目录是否存在
                            if not path.parent.exists():
                                st.warning(f"⚠️ 父目录不存在: {path.parent}")
                                st.info(f"请先创建父目录，或输入有效的路径")

                            # 检查是否已存在
                            elif path.exists():
                                if (path / "lit_project.toml").exists():
                                    st.warning("⚠️ 项目已存在")
                                    st.info("请切换到 '打开项目' 标签打开现有项目")
                                else:
                                    st.warning("⚠️ 文件夹已存在但没有项目配置")
                                    st.info("请在空文件夹中创建项目，或使用其他名称")
                            else:
                                # 创建项目
                                project = Project.create(
                                    folder_path=str(path),
                                    description=description,
                                    topic=topic,
                                    objective=objective
                                )
                                st.session_state.current_project = project
                                st.success(f"[OK] 已创建项目: {project.name}")
                                st.balloons()  # 庆祝动画
                                st.rerun()

                        except PermissionError:
                            st.error("[错误] 没有权限创建文件夹")
                            st.info("请检查路径权限，或尝试在其他位置创建")
                        except Exception as e:
                            st.error(f"[错误] 创建项目失败: {e}")
                            st.exception(e)
                    else:
                        st.warning("请输入项目路径")

            # Tab 3: 最近项目
            with tab3:
                st.subheader("最近打开的项目")

                # 显示最近项目
                recent_projects = Project.get_recent_projects(max_count=10)

                if recent_projects:
                    for i, path in enumerate(recent_projects):
                        col_a, col_b, col_c = st.columns([5, 1, 1])
                        with col_a:
                            st.text(path)
                        with col_b:
                            if st.button("打开", key=f"recent_open_{i}"):
                                try:
                                    project = Project.open_folder(path, auto_init=False)
                                    st.session_state.current_project = project
                                    st.success(f"[OK] 已打开: {project.name}")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"[错误] 打开失败: {e}")
                        with col_c:
                            # 检查项目是否存在
                            exists = Path(path).exists() and (Path(path) / "lit_project.toml").exists()
                            if not exists:
                                st.caption("❌ 不存在")
                else:
                    st.info("还没有打开过项目")

    # 右侧说明栏
    with col2:
        st.subheader("💡 使用说明")

        st.markdown("""
        **工作流程:**

        1. 📥 **导入数据**
           上传 BibTeX、CSV 等文献数据

        2. 🔍 **智能去重**
           自动识别并合并重复文献

        3. 🤖 **AI 筛选**
           使用 AI 辅助筛选相关文献

        4. 📊 **数据分析**
           生成可视化分析报告

        **项目结构:**
        ```
        my_project/
        ├── lit_project.toml
        ├── data/
        │   ├── raw/
        │   ├── intermediate/
        │   └── processed/
        └── reports/
        ```
        """)

        st.divider()

        st.subheader("🔧 配置")

        if st.session_state.global_config:
            config = st.session_state.global_config
            st.text(f"LLM 提供商: {len(config.llm_providers)}")

            if st.button("查看配置"):
                st.json(config.llm_providers)


def _render_project_home():
    """渲染项目主页。"""
    project = st.session_state.current_project

    st.title(f"📁 {project.name}")

    # 项目信息
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("当前阶段", project.get_stage())

    with col2:
        files = project.list_files("raw")
        st.metric("原始文件", len(files))

    with col3:
        stats = project.get_stats()
        st.metric("总文件数", sum(stats['files'].values()))

    st.divider()

    # 项目统计
    st.subheader("📊 项目统计")

    stats = project.get_stats()

    left, right = st.columns([1, 1])

    with left:
        st.write("**文件分布**")
        for stage, count in stats['files'].items():
            st.text(f"{stage}: {count}")

    with right:
        st.write("**项目信息**")
        st.text(f"创建时间: {stats['created'][:10]}")
        st.text(f"描述: {stats['description']}")

    st.divider()

    # 根据阶段显示操作引导
    stage = project.get_stage()

    if stage == "import":
        st.info("📥 当前阶段：请导入文献数据")
        if st.button("前往导入页面", type="primary"):
            st.session_state.page = "import"
            st.rerun()

    elif stage == "dedup":
        st.info("🔍 当前阶段：请进行去重处理")
        if st.button("前往去重页面", type="primary"):
            st.session_state.page = "dedup"
            st.rerun()

    elif stage == "screen":
        st.info("🤖 当前阶段：请进行文献筛选")
        if st.button("前往筛选页面", type="primary"):
            st.session_state.page = "screen"
            st.rerun()

    elif stage == "analyze":
        st.info("📊 当前阶段：可以进行数据分析")
        if st.button("前往分析页面", type="primary"):
            st.session_state.page = "analyze"
            st.rerun()


def _render_import_page():
    """渲染数据导入页面。"""
    st.title("📥 导入文献数据")

    project = st.session_state.current_project

    st.info(f"当前项目: {project.name} | 数据将保存至: `data/raw/`")

    st.divider()

    # 文件上传
    with st.expander("📂 上传文件", expanded=True):
        uploaded_files = st.file_uploader(
            "选择文献文件",
            type=["bib", "csv", "txt", "nbib", "ris"],
            accept_multiple_files=True,
            help="支持 BibTeX, CSV, RIS, NBIB 等格式"
        )

        if uploaded_files:
            st.write(f"已选择 {len(uploaded_files)} 个文件:")
            for file in uploaded_files:
                st.text(f"  📄 {file.name} ({file.size} bytes)")

            col_a, col_b = st.columns(2)

            with col_a:
                if st.button("💾 保存文件", type="primary"):
                    saved_count = 0
                    for file in uploaded_files:
                        try:
                            save_path = project.raw_dir / file.name
                            with open(save_path, "wb") as f:
                                f.write(file.getbuffer())
                            saved_count += 1
                        except Exception as e:
                            st.error(f"❌ 保存 {file.name} 失败: {e}")

                    if saved_count > 0:
                        st.success(f"✅ 已保存 {saved_count} 个文件")

                        # 检查是否有数据
                        if project.has_data("raw"):
                            st.info("🎉 数据导入完成！可以继续去重处理")

                            if st.button("🔍 前往去重", type="primary"):
                                project.set_stage("dedup")
                                st.rerun()

            with col_b:
                if st.button("🔄 清空选择"):
                    st.rerun()

    # 已导入文件列表
    st.divider()
    st.subheader("📋 已导入的文件")

    existing_files = project.list_files("raw")

    if existing_files:
        for file in existing_files:
            with st.expander(f"📄 {file.name}"):
                st.text(f"路径: {file}")
                st.text(f"大小: {file.stat().st_size} bytes")

                # 预览前几行（文本文件）
                if file.suffix in ['.bib', '.txt', '.csv']:
                    try:
                        with open(file, 'r', encoding='utf-8') as f:
                            preview = f.read(500)
                            st.code(preview, language="text")
                    except:
                        st.caption("（无法预览）")
    else:
        st.info("还没有导入文件")

    # 返回按钮
    if st.button("← 返回项目主页"):
        st.session_state.page = "home"
        st.rerun()


def _render_dedup_page():
    """渲染去重页面。"""
    st.title("🔍 智能去重")

    project = st.session_state.current_project

    # 显示原始数据
    st.subheader("📋 原始数据")

    if not project.has_data("raw"):
        st.warning("⚠️ 没有找到原始数据，请先导入")
        if st.button("← 返回项目主页"):
            st.session_state.page = "home"
            st.rerun()
        return

    files = project.list_files("raw")
    st.write(f"共有 {len(files)} 个文件：")
    for file in files:
        st.text(f"  📄 {file.name} ({file.stat().st_size} bytes)")

    st.divider()

    # 去重参数配置
    st.subheader("⚙️ 去重配置")

    col1, col2 = st.columns(2)

    with col1:
        fuzzy_threshold = st.slider(
            "模糊匹配阈值",
            min_value=80,
            max_value=100,
            value=95,
            help="标题相似度阈值，越高越严格"
        )

    with col2:
        st.write("**说明**")
        st.info("DOI 相同的文献会被自动合并")
        st.info("标题相似的文献会被合并")

    st.divider()

    # 运行去重按钮
    if st.button("🔍 开始去重", type="primary"):
        with st.spinner("正在去重..."):
            try:
                # 导入 DeduplicatorEngine
                from lit_metrics.dedup import DeduplicatorEngine

                # 创建引擎
                engine = DeduplicatorEngine(fuzzy_threshold=fuzzy_threshold)

                # 加载文件
                file_paths = [str(f) for f in files]
                engine.load_files(file_paths)

                # 执行去重
                result = engine.deduplicate()

                # 显示结果
                st.success(f"✅ 去重完成！")
                st.divider()

                # 统计信息
                st.subheader("📊 去重统计")

                col1, col2, col3 = st.columns(3)
                col1.metric("原始数量", result['original_count'])
                col2.metric("去重后", result['final_count'])
                col3.metric("去除重复", result['duplicates_removed'])

                st.divider()

                # 保存结果
                st.subheader("💾 保存结果")

                output_name = st.text_input(
                    "输出文件名",
                    value="deduplicated.bib",
                    help="保存到 data/intermediate/"
                )

                col_a, col_b = st.columns(2)

                with col_a:
                    if st.button("保存去重结果", type="primary"):
                        output_path = project.intermediate_dir / output_name

                        # 确保目录存在
                        project.intermediate_dir.mkdir(parents=True, exist_ok=True)

                        # 保存结果
                        engine.save_result(str(output_path))

                        st.success(f"✅ 已保存到: {output_path}")

                        # 更新项目阶段
                        project.set_stage("screen")

                        if st.button("🤖 前往筛选"):
                            st.session_state.page = "screen"
                            st.rerun()

                with col_b:
                    st.caption("保存后自动跳转到筛选页面")

            except Exception as e:
                st.error(f"❌ 去重失败: {e}")
                st.exception(e)

    st.divider()

    # 返回按钮
    if st.button("← 返回项目主页"):
        st.session_state.page = "home"
        st.rerun()


def _render_screen_page():
    """渲染筛选页面。"""
    st.title("🤖 AI 辅助筛选")

    project = st.session_state.current_project

    # 显示去重后的数据
    st.subheader("📋 中间数据")

    if not project.has_data("intermediate"):
        st.warning("⚠️ 没有找到中间数据，请先进行去重")
        if st.button("← 返回项目主页"):
            st.session_state.page = "home"
            st.rerun()
        return

    files = project.list_files("intermediate")
    st.write(f"共有 {len(files)} 个文件：")
    for file in files:
        st.text(f"  📄 {file.name}")

    # 选择要筛选的文件
    st.divider()
    st.subheader("📂 选择文献文件")

    selected_file = st.selectbox(
        "选择要筛选的 BibTeX 文件",
        options=[f.name for f in files]
    )

    if selected_file:
        file_path = None
        for f in files:
            if f.name == selected_file:
                file_path = f
                break

        st.divider()
        st.subheader("⚙️ 筛选配置")

        # 研究主题
        topic = st.text_area(
            "研究主题",
            value=project.config.get('research', {}).get('topic', ''),
            height=100,
            help="描述你的研究主题，帮助 AI 判断文献相关性"
        )

        # 筛选标准
        criteria_str = st.text_area(
            "筛选标准（可选）",
            value="",
            height=80,
            help="每行一个标准，例如：'发表在核心期刊'、'有实验数据'等"
        )

        # 批处理设置
        col1, col2 = st.columns(2)
        with col1:
            batch_size = st.number_input(
                "批处理大小",
                min_value=1,
                max_value=50,
                value=10,
                help="每次 LLM 调用处理的文献数量"
            )

        with col2:
            st.caption("提示：批处理越大，速度越快，但可能失败率也越高")

        # 加载文献
        if st.button("📥 加载文献", type="secondary"):
            try:
                from lit_metrics.screening import ScreeningEngine

                engine = ScreeningEngine(topic=topic)
                count = engine.load_bibtex(str(file_path))

                st.success(f"✅ 已加载 {count} 条文献")

                # 显示文献预览
                with st.expander("📄 文献预览（前 5 条）"):
                    for i, entry in enumerate(engine.entries[:5]):
                        st.text(f"**{i+1}. {entry.get('title', 'No title')}**")
                        st.caption(f"作者: {entry.get('author', 'Unknown')}")
                        st.caption(f"摘要: {entry.get('abstract', 'No abstract')[:100]}...")

                # 保存到 session state
                st.session_state.screening_engine = engine
                st.session_state.screening_file = file_path

            except Exception as e:
                st.error(f"❌ 加载失败: {e}")
                st.exception(e)

        # 执行筛选
        st.divider()

        if "screening_engine" in st.session_state:
            engine = st.session_state.screening_engine

            # 显示进度
            progress = engine.get_progress()
            col1, col2, col3 = st.columns(3)
            col1.metric("总数", progress['total'])
            col2.metric("已处理", progress['processed'])
            col3.metric("剩余", progress['total'] - progress['processed'])

            # 选择筛选范围
            st.write("**筛选范围**")
            scope = st.radio(
                "选择要筛选的文献",
                ["全部文献", "自定义 ID 范围"],
                horizontal=True
            )

            entry_ids = None
            if scope == "自定义 ID 范围":
                ids_input = st.text_area(
                    "输入文献 ID（每行一个）",
                    height=150,
                    help="从文献列表中复制 ID"
                )
                if ids_input:
                    entry_ids = [id.strip() for id in ids_input.strip().split('\n') if id.strip()]
                    st.info(f"已选择 {len(entry_ids)} 条文献")

            # 开始筛选
            if st.button("🤖 开始筛选", type="primary"):
                if not topic:
                    st.warning("⚠️ 请先输入研究主题")
                else:
                    try:
                        from lit_metrics.core.llm import LLMManager

                        # 初始化 LLM 管理器
                        llm_manager = LLMManager()

                        # 确定要筛选的 ID
                        if entry_ids is None:
                            entry_ids = [e.get('id') for e in engine.entries]

                        # 创建进度条
                        progress_bar = st.progress(0)
                        status_text = st.empty()

                        # 执行筛选
                        criteria = [c.strip() for c in criteria_str.split('\n') if c.strip()] if criteria_str else None

                        # 更新引擎配置
                        engine.topic = topic
                        engine.criteria = criteria or []

                        # 分批处理
                        batch_size_actual = min(batch_size, len(entry_ids))
                        total_batches = (len(entry_ids) + batch_size_actual - 1) // batch_size_actual

                        for i in range(0, len(entry_ids), batch_size_actual):
                            batch_ids = entry_ids[i:i+batch_size_actual]
                            batch_num = i // batch_size_actual + 1

                            status_text.text(f"正在处理批次 {batch_num}/{total_batches}...")

                            # 筛选这批
                            results = engine.screen_batch(
                                batch_ids,
                                llm_manager,
                                batch_size=batch_size
                            )

                            # 更新结果
                            for result in results:
                                for entry in engine.entries:
                                    if entry.get('id') == result.get('id'):
                                        entry.update(result)
                                        break

                            # 更新进度
                            progress = (i + len(batch_ids)) / len(entry_ids)
                            progress_bar.progress(progress)

                        progress_bar.empty()
                        status_text.empty()

                        st.success(f"✅ 筛选完成！")

                        # 显示结果统计
                        decisions = [e.get('decision', 'undecided') for e in engine.entries]
                        included = decisions.count('include')
                        excluded = decisions.count('exclude')
                        uncertain = decisions.count('uncertain')

                        st.divider()
                        st.subheader("📊 筛选结果")

                        col1, col2, col3 = st.columns(3)
                        col1.metric("✅ 包含", included, delta_color="normal")
                        col2.metric("❌ 排除", excluded, delta_color="normal")
                        col3.metric("❓ 不确定", uncertain, delta_color="off")

                        # 保存结果
                        st.divider()
                        st.subheader("💾 保存结果")

                        output_name = st.text_input(
                            "输出文件名",
                            value="screened_results.csv",
                            help="保存到 data/processed/"
                        )

                        if st.button("💾 保存结果", type="primary"):
                            output_path = project.processed_dir / output_name

                            # 确保目录存在
                            project.processed_dir.mkdir(parents=True, exist_ok=True)

                            # 导出
                            engine.export_results(str(output_path))

                            st.success(f"✅ 已保存到: {output_path}")

                            # 更新项目阶段
                            project.set_stage("analyze")

                            if st.button("📊 前往分析"):
                                st.session_state.page = "analyze"
                                st.rerun()

                    except Exception as e:
                        st.error(f"❌ 筛选失败: {e}")
                        st.exception(e)

    st.divider()

    # 返回按钮
    if st.button("← 返回项目主页"):
        st.session_state.page = "home"
        st.rerun()


def _render_analyze_page():
    """渲染分析页面。"""
    st.title("📊 数据分析")

    project = st.session_state.current_project

    # 显示最终数据
    st.subheader("📋 筛选后的数据")

    if not project.has_data("processed"):
        st.warning("⚠️ 没有找到最终数据，请先进行筛选")
        if st.button("← 返回项目主页"):
            st.session_state.page = "home"
            st.rerun()
        return

    files = project.list_files("processed")
    st.write(f"共有 {len(files)} 个文件：")
    for file in files:
        st.text(f"  📄 {file.name}")

    st.divider()

    # 选择文件分析
    st.subheader("📂 选择分析文件")

    selected_file = st.selectbox(
        "选择要分析的文件",
        options=[f.name for f in files]
    )

    if selected_file:
        file_path = None
        for f in files:
            if f.name == selected_file:
                file_path = f
                break

        st.divider()
        st.subheader("⚙️ 分析选项")

        # 分析类型
        analysis_type = st.selectbox(
            "分析类型",
            ["基础统计", "年份分布", "类型分布"]
        )

        if st.button("📊 开始分析", type="primary"):
            try:
                from lit_metrics.analysis.stats import BasicAnalyzer

                analyzer = BasicAnalyzer()

                # 加载数据
                ext = file_path.suffix.lower()
                if ext == '.csv':
                    analyzer.load_csv(str(file_path))
                elif ext == '.bib':
                    analyzer.load_bibtex(str(file_path))
                else:
                    st.warning(f"不支持的文件格式: {ext}")
                    return

                st.success(f"✅ 已加载 {len(analyzer.df)} 条记录")

                # 根据类型显示分析
                if analysis_type == "基础统计":
                    stats = analyzer.get_basic_stats()

                    col1, col2, col3 = st.columns(3)
                    col1.metric("总数量", stats.get('total', 0))
                    col2.metric("有 DOI", stats.get('has_doi', 0))
                    col3.metric("年份范围", f"{min(stats.get('years', {}).keys())}-{max(stats.get('years', {}).keys())}" if stats.get('years') else "N/A")

                elif analysis_type == "年份分布":
                    years = analyzer._get_year_distribution()

                    if years:
                        st.write("**年份分布**")
                        import pandas as pd
                        import plotly.express as px

                        df_years = pd.DataFrame({
                            'Year': list(years.keys()),
                            'Count': list(years.values())
                        })

                        fig = px.bar(df_years, x='Year', y='Count', title='发文量年份分布')
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("没有年份数据")

                elif analysis_type == "类型分布":
                    types = analyzer._get_type_distribution()

                    if types:
                        st.write("**文献类型分布**")
                        import pandas as pd
                        import plotly.express as px

                        df_types = pd.DataFrame({
                            'Type': list(types.keys()),
                            'Count': list(types.values())
                        })

                        fig = px.pie(df_types, names='Type', values='Count', title='文献类型分布')
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("没有类型数据")

            except Exception as e:
                st.error(f"❌ 分析失败: {e}")
                st.exception(e)

    st.divider()

    # 返回按钮
    if st.button("← 返回项目主页"):
        st.session_state.page = "home"
        st.rerun()


if __name__ == "__main__":
    main()
