"""
测试项目创建功能
"""

import sys
import tempfile
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from lit_metrics.core import Project

def test_create_project():
    """测试创建项目"""
    print("测试 1: 创建项目")
    print("-" * 50)

    with tempfile.TemporaryDirectory() as temp_dir:
        project_path = Path(temp_dir) / "test_project"

        try:
            print(f"创建项目路径: {project_path}")
            project = Project.create(str(project_path))

            print(f"✅ 项目创建成功!")
            print(f"   - 名称: {project.name}")
            print(f"   - 路径: {project.path}")
            print(f"   - 配置文件: {project.config_file}")
            print(f"   - 配置文件存在: {project.config_file.exists()}")
            print(f"   - 阶段: {project.get_stage()}")

            # 检查目录结构
            print(f"\n目录结构:")
            print(f"   - data/raw 存在: {project.raw_dir.exists()}")
            print(f"   - data/intermediate 存在: {project.intermediate_dir.exists()}")
            print(f"   - data/processed 存在: {project.processed_dir.exists()}")
            print(f"   - reports 存在: {project.reports_dir.exists()}")

            # 读取配置文件
            if project.config_file.exists():
                with open(project.config_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                print(f"\n配置文件内容:")
                print(content)

        except Exception as e:
            print(f"❌ 创建项目失败: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_create_project()
