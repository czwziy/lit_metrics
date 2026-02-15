"""
基础统计分析模块。

提供简单的文献统计分析功能：
- 基础统计（总数、年份分布、来源分布）
- 数据框加载工具
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from lit_metrics.core.logging import LoggerMixin
from lit_metrics.core.exceptions import DataLoadingError


class BasicAnalyzer(LoggerMixin):
    """基础文献统计分析。"""

    def __init__(self):
        """初始化分析器。"""
        super().__init__()
        self.df: pd.DataFrame = None

    def load_csv(self, file_path: str) -> None:
        """
        加载 CSV 数据。

        Args:
            file_path: CSV 文件路径
        """
        self.logger.info(f"加载数据: {file_path}")

        try:
            self.df = pd.read_csv(file_path)
            self.logger.info(f"已加载 {len(self.df)} 条记录")
        except Exception as e:
            raise DataLoadingError(f"加载 CSV 失败: {e}")

    def load_bibtex(self, file_path: str) -> None:
        """
        加载 BibTeX 数据。

        Args:
            file_path: BibTeX 文件路径
        """
        self.logger.info(f"加载 BibTeX: {file_path}")

        try:
            import bibtexparser
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            bib_database = bibtexparser.loads(content)

            # 转换为 DataFrame
            entries = []
            for entry in bib_database.entries:
                # 兼容新旧版本的 bibtexparser
                if isinstance(entry, dict):
                    # 新版本：字典格式
                    entries.append({
                        'id': entry.get('ID', ''),
                        'type': entry.get('ENTRYTYPE', 'article'),
                        'title': entry.get('title', ''),
                        'author': entry.get('author', ''),
                        'year': entry.get('year', ''),
                        'doi': entry.get('doi', ''),
                        'journal': entry.get('journal', ''),
                        'abstract': entry.get('abstract', ''),
                    })
                else:
                    # 旧版本：对象格式
                    entries.append({
                        'id': entry.key,
                        'type': entry.type,
                        'title': entry.fields.get('title', ''),
                        'author': entry.fields.get('author', ''),
                        'year': entry.fields.get('year', ''),
                        'doi': entry.fields.get('doi', ''),
                        'journal': entry.fields.get('journal', ''),
                        'abstract': entry.fields.get('abstract', ''),
                    })

            self.df = pd.DataFrame(entries)
            self.logger.info(f"已加载 {len(self.df)} 条文献")

        except Exception as e:
            raise DataLoadingError(f"加载 BibTeX 失败: {e}")

    def get_basic_stats(self) -> Dict[str, any]:
        """
        获取基础统计信息。

        Returns:
            统计字典
        """
        if self.df is None or self.df.empty:
            return {}

        stats = {
            'total': len(self.df),
            'years': self._get_year_distribution(),
            'types': self._get_type_distribution(),
            'has_doi': self.df['doi'].notna().sum(),
        }

        return stats

    def _get_year_distribution(self) -> Dict[str, int]:
        """获取年份分布。"""
        try:
            # 清理年份数据
            years = self.df['year'].dropna().astype(str)
            years = years.str.extract(r'(\d{4})')[0].dropna().astype(int)

            # 统计
            year_counts = years.value_counts().sort_index().to_dict()

            return dict(sorted(year_counts.items()))

        except:
            return {}

    def _get_type_distribution(self) -> Dict[str, int]:
        """获取文献类型分布。"""
        try:
            type_counts = self.df['type'].value_counts().to_dict()
            return type_counts
        except:
            return {}

    def get_top_items(self, column: str, n: int = 10) -> pd.DataFrame:
        """
        获取某列的前 N 项。

        Args:
            column: 列名
            n: 返回数量

        Returns:
            前 N 项的 DataFrame
        """
        if self.df is None or self.df.empty:
            return pd.DataFrame()

        if column not in self.df.columns:
            return pd.DataFrame()

        try:
            top = self.df[column].value_counts().head(n)
            return top
        except:
            return pd.DataFrame()

    def filter_by_decision(self, decision: str) -> pd.DataFrame:
        """
        按筛选决策过滤。

        Args:
            decision: 决策类型 (include/exclude/uncertain)

        Returns:
            过滤后的 DataFrame
        """
        if self.df is None or 'decision' not in self.df.columns:
            return pd.DataFrame()

        return self.df[self.df['decision'] == decision]


# 便捷函数
def analyze_file(file_path: str) -> Dict[str, any]:
    """
    分析文献文件。

    Args:
        file_path: 文件路径

    Returns:
        统计信息
    """
    analyzer = BasicAnalyzer()

    # 根据扩展名加载
    ext = Path(file_path).suffix.lower()

    if ext == '.csv':
        analyzer.load_csv(file_path)
    elif ext == '.bib':
        analyzer.load_bibtex(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {ext}")

    return analyzer.get_basic_stats()
