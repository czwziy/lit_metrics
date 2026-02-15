"""
Project management for lit_metrics (按原计划 PHASE1_FOUNDATION.md 实现).

基于文件夹的项目管理：
- 用户选择任意文件夹作为项目根目录
- 项目配置文件：lit_project.toml
- 标准目录结构：data/{raw,intermediate,processed}/
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import toml
import yaml

from lit_metrics.core.global_config import get_global_config


class Project:
    """
    项目管理类（文件夹模式）。

    项目结构：
        my_research_project/
        ├── lit_project.toml     # 项目配置
        ├── data/
        │   ├── raw/             # 原始导入数据
        │   ├── intermediate/    # 中间过程数据
        │   └── processed/       # 最终清洗数据
        └── reports/             # 导出的报告
    """

    def __init__(self, folder_path: str):
        """
        初始化项目实例。

        Args:
            folder_path: 项目文件夹路径
        """
        self.path = Path(folder_path).resolve()
        self.name = self.path.name

        # 配置文件路径
        self.config_file = self.path / "lit_project.toml"

        # 数据目录
        self.data_dir = self.path / "data"
        self.raw_dir = self.data_dir / "raw"
        self.intermediate_dir = self.data_dir / "intermediate"
        self.processed_dir = self.data_dir / "processed"

        # 报告目录
        self.reports_dir = self.path / "reports"

        # 项目配置（字典形式）
        self.config: Dict = {}

        # 加载配置
        if self.exists():
            self._load_config()

    @classmethod
    def open_folder(cls, folder_path: str, auto_init: bool = True) -> "Project":
        """
        打开任意文件夹作为项目（原计划模式）。

        Args:
            folder_path: 文件夹路径
            auto_init: 如果项目不存在，是否自动初始化

        Returns:
            Project 实例

        Raises:
            FileNotFoundError: 如果文件夹不存在且不自动初始化
        """
        path = Path(folder_path).resolve()

        if not path.exists():
            if auto_init:
                return cls.create(folder_path)
            else:
                raise FileNotFoundError(f"文件夹不存在: {folder_path}")

        # 如果配置文件不存在，自动初始化
        if not (path / "lit_project.toml").exists():
            if auto_init:
                return cls.create(folder_path)
            else:
                raise FileNotFoundError(f"项目配置文件不存在: {path / 'lit_project.toml'}")

        return cls(folder_path)

    @classmethod
    def create(cls, folder_path: str, description: str = "",
              topic: str = "", objective: str = "") -> "Project":
        """
        创建新项目（在指定文件夹）。

        Args:
            folder_path: 项目文件夹路径
            description: 项目描述
            topic: 研究主题
            objective: 研究目标

        Returns:
            Project 实例
        """
        path = Path(folder_path).resolve()

        # 创建目录结构
        path.mkdir(parents=True, exist_ok=True)
        (path / "data" / "raw").mkdir(parents=True, exist_ok=True)
        (path / "data" / "intermediate").mkdir(parents=True, exist_ok=True)
        (path / "data" / "processed").mkdir(parents=True, exist_ok=True)
        (path / "reports").mkdir(parents=True, exist_ok=True)

        # 创建配置文件
        config = {
            "project": {
                "name": path.name,
                "description": description,
                "created": datetime.now().isoformat(),
                "version": "1.0.0",
            },
            "research": {
                "topic": topic,
                "objective": objective,
            },
            "workflow": {
                "stage": "import",  # import -> dedup -> screen -> analyze
                "last_updated": datetime.now().isoformat(),
            }
        }

        config_file = path / "lit_project.toml"
        with open(config_file, 'w', encoding='utf-8') as f:
            toml.dump(config, f)

        print(f"[Project] 项目已创建: {path}")

        # 添加到最近打开列表
        global_config = get_global_config()
        global_config.add_recent_project(str(path))

        return cls(folder_path)

    def exists(self) -> bool:
        """检查项目是否存在（必须有 lit_project.toml）。"""
        return self.path.exists() and self.config_file.exists()

    def _load_config(self):
        """加载项目配置。"""
        if not self.config_file.exists():
            return

        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                if self.config_file.suffix == '.toml':
                    self.config = toml.load(f)
                elif self.config_file.suffix in ['.yaml', '.yml']:
                    self.config = yaml.safe_load(f)

            print(f"[Project] 已加载配置: {self.config_file}")

        except Exception as e:
            print(f"[Project] 加载配置失败: {e}")
            self.config = {}

    def save_config(self) -> bool:
        """保存项目配置。"""
        try:
            # 更新时间戳
            if 'workflow' in self.config:
                self.config['workflow']['last_updated'] = datetime.now().isoformat()

            with open(self.config_file, 'w', encoding='utf-8') as f:
                toml.dump(self.config, f)

            return True

        except Exception as e:
            print(f"[Project] 保存配置失败: {e}")
            return False

    def get_stage(self) -> str:
        """获取当前工作流阶段。"""
        return self.config.get('workflow', {}).get('stage', 'import')

    def set_stage(self, stage: str):
        """设置工作流阶段。"""
        if 'workflow' not in self.config:
            self.config['workflow'] = {}

        self.config['workflow']['stage'] = stage
        self.save_config()

    def get_data_file(self, stage: str, filename: str = "references.csv") -> Path:
        """
        获取指定阶段的数据文件路径。

        Args:
            stage: 阶段名称 (raw/intermediate/processed)
            filename: 文件名

        Returns:
            文件路径
        """
        stage_dir = getattr(self, f"{stage}_dir")
        return stage_dir / filename

    def has_data(self, stage: str) -> bool:
        """
        检查指定阶段是否有数据。

        Args:
            stage: 阶段名称 (raw/intermediate/processed)

        Returns:
            是否有数据
        """
        stage_dir = getattr(self, f"{stage}_dir")
        return stage_dir.exists() and any(stage_dir.iterdir())

    def list_files(self, stage: str) -> List[Path]:
        """
        列出指定阶段的所有文件。

        Args:
            stage: 阶段名称

        Returns:
            文件路径列表
        """
        stage_dir = getattr(self, f"{stage}_dir", None)
        if not stage_dir or not stage_dir.exists():
            return []

        return list(stage_dir.glob('*.*'))

    def get_stats(self) -> Dict:
        """获取项目统计信息。"""
        stats = {
            'name': self.name,
            'path': str(self.path),
            'stage': self.get_stage(),
            'created': self.config.get('project', {}).get('created', ''),
            'description': self.config.get('project', {}).get('description', ''),
            'files': {},
        }

        # 统计各阶段文件数量
        for stage in ['raw', 'intermediate', 'processed']:
            files = self.list_files(stage)
            stats['files'][stage] = len(files)

        return stats

    def delete(self, delete_files: bool = False) -> bool:
        """
        删除项目。

        Args:
            delete_files: 是否删除文件（默认只从 MRU 移除）

        Returns:
            是否成功
        """
        # 从全局配置的 MRU 列表中移除
        global_config = get_global_config()
        while str(self.path) in global_config.ui_recent_projects:
            global_config.ui_recent_projects.remove(str(self.path))
        global_config.save()

        if delete_files and self.path.exists():
            import shutil
            shutil.rmtree(self.path)
            print(f"[Project] 已删除项目文件: {self.path}")

        return True

    @classmethod
    def get_recent_projects(cls, max_count: int = 10) -> List[str]:
        """
        获取最近打开的项目列表。

        Args:
            max_count: 最大返回数量

        Returns:
            项目路径列表
        """
        global_config = get_global_config()
        return global_config.ui_recent_projects[:max_count]

    def __repr__(self) -> str:
        return f"Project('{self.name}', stage='{self.get_stage()}')"
