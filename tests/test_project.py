"""
测试 Project 和 GlobalConfig 功能。

运行测试:
    cd d:\Codes\lit_metrics
    python -m pytest tests/test_project.py -v
"""

import os
import tempfile
import shutil
from pathlib import Path

import pytest

from lit_metrics.core import Project, get_global_config


class TestGlobalConfig:
    """测试全局配置管理。"""

    def test_get_global_config(self):
        """测试获取全局配置实例。"""
        config = get_global_config()
        assert config is not None
        assert hasattr(config, 'llm_providers')
        assert hasattr(config, 'ui_recent_projects')

    def test_add_llm_provider(self):
        """测试添加 LLM 提供商。"""
        config = get_global_config()
        initial_count = len(config.llm_providers)

        # 添加测试提供商
        config.add_llm_provider(
            name="test_provider",
            api_key="test_key",
            base_url="https://api.test.com/v1",
            model="test-model"
        )

        assert len(config.llm_providers) > initial_count

        # 清理
        config.remove_llm_provider("test_provider")

    def test_add_recent_project(self):
        """测试添加最近打开的项目。"""
        config = get_global_config()

        # 添加测试项目路径
        test_path = "/tmp/test_project"
        config.add_recent_project(test_path)

        assert test_path in config.ui_recent_projects
        assert config.ui_recent_projects[0] == test_path

        # 清理
        while test_path in config.ui_recent_projects:
            config.ui_recent_projects.remove(test_path)
        config.save()


class TestProject:
    """测试项目管理（文件夹模式）。"""

    @pytest.fixture
    def temp_dir(self):
        """临时目录 fixture。"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        # 清理
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_create_project(self, temp_dir):
        """测试创建项目。"""
        project_path = os.path.join(temp_dir, "test_project")

        project = Project.create(
            folder_path=project_path,
            description="测试项目",
            topic="文献计量分析",
            objective="测试文献管理功能"
        )

        # 验证项目结构
        assert project.exists()
        assert project.name == "test_project"
        assert (project.path / "lit_project.toml").exists()
        assert project.raw_dir.exists()
        assert project.intermediate_dir.exists()
        assert project.processed_dir.exists()
        assert project.reports_dir.exists()

        # 验证配置
        assert project.config['project']['name'] == "test_project"
        assert project.config['project']['description'] == "测试项目"
        assert project.config['research']['topic'] == "文献计量分析"
        assert project.get_stage() == "import"

    def test_open_folder_auto_init(self, temp_dir):
        """测试打开文件夹（自动初始化）。"""
        project_path = os.path.join(temp_dir, "auto_init_project")

        # 文件夹不存在，自动创建
        project = Project.open_folder(project_path, auto_init=True)

        assert project.exists()
        assert (project.path / "lit_project.toml").exists()

    def test_open_existing_project(self, temp_dir):
        """测试打开已存在的项目。"""
        project_path = os.path.join(temp_dir, "existing_project")

        # 先创建项目
        Project.create(project_path, description="已存在的项目")

        # 再打开
        project = Project.open_folder(project_path, auto_init=False)

        assert project.exists()
        assert project.config['project']['description'] == "已存在的项目"

    def test_workflow_stages(self, temp_dir):
        """测试工作流阶段管理。"""
        project_path = os.path.join(temp_dir, "workflow_test")
        project = Project.create(project_path)

        # 初始阶段
        assert project.get_stage() == "import"

        # 更新阶段
        project.set_stage("dedup")
        assert project.get_stage() == "dedup"

        project.set_stage("screen")
        assert project.get_stage() == "screen"

        project.set_stage("analyze")
        assert project.get_stage() == "analyze"

    def test_get_stats(self, temp_dir):
        """测试获取项目统计。"""
        project_path = os.path.join(temp_dir, "stats_test")
        project = Project.create(project_path)

        stats = project.get_stats()

        assert 'name' in stats
        assert 'path' in stats
        assert 'stage' in stats
        assert 'files' in stats
        assert stats['name'] == "stats_test"
        assert stats['stage'] == "import"

    def test_data_files(self, temp_dir):
        """测试数据文件管理。"""
        project_path = os.path.join(temp_dir, "data_test")
        project = Project.create(project_path)

        # 创建测试文件
        test_file = project.raw_dir / "test.bib"
        test_file.write_text("@article{test, title={Test}}")

        # 检查是否有数据
        assert project.has_data("raw")
        assert not project.has_data("intermediate")

        # 列出文件
        files = project.list_files("raw")
        assert len(files) == 1
        assert files[0].name == "test.bib"

    def test_mru_projects(self, temp_dir):
        """测试最近打开项目列表。"""
        # 创建多个项目
        project1_path = os.path.join(temp_dir, "mru_test1")
        project2_path = os.path.join(temp_dir, "mru_test2")

        project1 = Project.create(project1_path)
        project2 = Project.create(project2_path)

        # 获取最近项目列表
        recent = Project.get_recent_projects(max_count=5)

        # 验证最近的项目在列表中
        assert str(project1.path) in recent
        assert str(project2.path) in recent

    def test_delete_project(self, temp_dir):
        """测试删除项目。"""
        project_path = os.path.join(temp_dir, "delete_test")
        project = Project.create(project_path)

        assert project.exists()

        # 删除（只从 MRU 移除，保留文件）
        project.delete(delete_files=False)

        # 文件仍然存在
        assert project.path.exists()

        # 删除文件
        project.delete(delete_files=True)
        assert not project.path.exists()


def test_full_workflow(tmp_path):
    """完整工作流测试。"""
    # 1. 创建项目
    project = Project.create(
        folder_path=os.path.join(tmp_path, "我的研究"),
        description="护理工程文献计量分析",
        topic="护理工程",
        objective="分析护理工程领域的文献"
    )

    # 2. 导入阶段
    assert project.get_stage() == "import"

    # 模拟导入数据
    (project.raw_dir / "references.bib").write_text("@article{test1}")
    (project.raw_dir / "references.csv").write_text("id,title\ntest1,Test")

    # 3. 去重阶段
    project.set_stage("dedup")
    assert project.get_stage() == "dedup"

    # 模拟去重输出
    (project.intermediate_dir / "deduped.bib").write_text("@article{test1}")

    # 4. 筛选阶段
    project.set_stage("screen")
    assert project.get_stage() == "screen"

    # 模拟筛选输出
    (project.processed_dir / "screened.csv").write_text("id,decision\ntest1,include")

    # 5. 分析阶段
    project.set_stage("analyze")
    assert project.get_stage() == "analyze"

    # 查看统计
    stats = project.get_stats()
    print(f"\n项目统计: {stats}")
    assert stats['files']['raw'] == 2
    assert stats['files']['intermediate'] == 1
    assert stats['files']['processed'] == 1


if __name__ == "__main__":
    # 快速手动测试
    print("=== 快速测试 Project 功能 ===\n")

    # 1. 创建测试项目
    import tempfile
    temp_dir = tempfile.mkdtemp()
    print(f"临时目录: {temp_dir}")

    project = Project.create(
        folder_path=os.path.join(temp_dir, "测试项目"),
        description="这是一个测试项目",
        topic="测试主题",
        objective="测试目标"
    )

    print(f"[OK] 项目已创建: {project.name}")
    print(f"  路径: {project.path}")
    print(f"  配置文件: {project.config_file}")
    print(f"  当前阶段: {project.get_stage()}")

    # 2. 查看目录结构
    print(f"\n[OK] 目录结构:")
    print(f"  raw/: {project.raw_dir}")
    print(f"  intermediate/: {project.intermediate_dir}")
    print(f"  processed/: {project.processed_dir}")
    print(f"  reports/: {project.reports_dir}")

    # 3. 测试工作流阶段
    print(f"\n[OK] 测试工作流:")
    for stage in ["import", "dedup", "screen", "analyze"]:
        project.set_stage(stage)
        print(f"  {stage}: {project.get_stage()}")

    # 4. 创建测试数据
    print(f"\n[OK] 创建测试数据:")
    (project.raw_dir / "test.csv").write_text("id,title\n1,Test")
    print(f"  已创建: {project.raw_dir / 'test.csv'}")
    print(f"  has_data('raw'): {project.has_data('raw')}")
    print(f"  文件列表: {[f.name for f in project.list_files('raw')]}")

    # 5. 查看统计
    stats = project.get_stats()
    print(f"\n[OK] 项目统计:")
    print(f"  名称: {stats['name']}")
    print(f"  阶段: {stats['stage']}")
    print(f"  描述: {stats['description']}")
    print(f"  文件数: {stats['files']}")

    # 6. 测试 MRU
    print(f"\n[OK] 最近打开项目:")
    recent = Project.get_recent_projects(max_count=3)
    for i, path in enumerate(recent[:3], 1):
        print(f"  {i}. {path}")

    print(f"\n[OK] 全部测试通过！")
    print(f"\n提示: 完整测试请运行:")
    print(f"  cd d:\\Codes\\lit_metrics")
    print(f"  python -m pytest tests/test_project.py -v")
