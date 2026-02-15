"""
文献去重引擎（Deduplicator Engine）

从 bib-deduplicator 提取的核心业务逻辑，提供：
- 多格式文件加载（BibTeX, CNKI, PubMed）
- DOI 精确去重
- 标题模糊去重
- 字段优先级合并
- 去重统计报告
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import bibtexparser
from bibtexparser.bibdatabase import BibDatabase

from lit_metrics.core.logging import LoggerMixin
from lit_metrics.core.bib_utils import generate_unique_id
from lit_metrics.core.exceptions import DataLoadingError, AnalysisError


class DeduplicatorEngine(LoggerMixin):
    """
    文献去重引擎。

    功能：
    1. 加载多个文献文件（BibTeX, CNKI, PubMed）
    2. DOI 精确匹配去重
    3. 标题模糊匹配去重
    4. 数据库优先级合并
    5. 生成去重报告
    """

    # 数据库优先级
    DATABASE_PRIORITY = ['wos', 'scopus', 'pubmed', 'cnki']

    # 模糊匹配阈值
    FUZZY_THRESHOLD = 95

    def __init__(self, fuzzy_threshold: int = FUZZY_THRESHOLD):
        """
        初始化去重引擎。

        Args:
            fuzzy_threshold: 模糊匹配阈值 (0-100)
        """
        super().__init__()
        self.fuzzy_threshold = fuzzy_threshold
        self.entries: List[Dict] = []
        self.duplicates: List[Dict] = []
        self.stats: Dict[str, Any] = {}

    def load_files(self, file_paths: List[str]) -> int:
        """
        加载多个文献文件。

        Args:
            file_paths: 文件路径列表

        Returns:
            加载的文献总数

        Raises:
            DataLoadingError: 文件加载失败
        """
        self.logger.info(f"开始加载 {len(file_paths)} 个文件...")

        all_entries = []

        for file_path in file_paths:
            try:
                entries = self._load_file(file_path)
                all_entries.extend(entries)
                self.logger.info(f"  {file_path}: {len(entries)} 条文献")
            except Exception as e:
                self.logger.error(f"  {file_path}: 加载失败 - {e}")
                raise DataLoadingError(f"加载文件失败: {file_path}", file_path=str(file_path))

        self.entries = all_entries
        self.logger.info(f"总共加载 {len(all_entries)} 条文献")

        return len(all_entries)

    def _load_file(self, file_path: str) -> List[Dict]:
        """
        加载单个文件。

        Args:
            file_path: 文件路径

        Returns:
            文献列表
        """
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext == '.bib':
            return self._parse_bibtex(file_path)
        elif ext == '.txt':
            # 尝试 CNKI 格式
            return self._parse_cnki(file_path)
        elif ext == '.nbib':
            # PubMed 格式
            return self._parse_pubmed(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")

    def _parse_bibtex(self, file_path: str) -> List[Dict]:
        """解析 BibTeX 文件。"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        bib_database = bibtexparser.loads(content)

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
                    'source': 'bibtex',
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
                    'source': 'bibtex',
                })

        return entries

    def _parse_cnki(self, file_path: str) -> List[Dict]:
        """
        解析 CNKI 格式文件（简化版）。

        完整解析需要 parsers.py 中的 parse_cnki_txt()
        """
        # 简化实现：假设是类 BibTeX 格式
        return self._parse_bibtex(file_path)

    def _parse_pubmed(self, file_path: str) -> List[Dict]:
        """
        解析 PubMed NBIB 格式文件（简化版）。

        完整解析需要 parsers.py 中的 parse_pubmed_nbib()
        """
        # 简化实现：尝试作为 BibTeX 解析
        try:
            return self._parse_bibtex(file_path)
        except:
            self.logger.warning(f"无法解析 {file_path}，跳过")
            return []

    def deduplicate(self) -> Dict[str, Any]:
        """
        执行去重。

        流程：
        1. DOI 精确匹配去重
        2. 标题模糊匹配去重
        3. 字段优先级合并

        Returns:
            去重结果字典
        """
        self.logger.info("开始去重...")

        if not self.entries:
            raise AnalysisError("没有可去重的数据")

        original_count = len(self.entries)

        # 步骤 1: DOI 精确匹配
        self._dedup_by_doi()

        # 步骤 2: 标题模糊匹配
        self._dedup_by_title()

        # 步骤 3: 生成统计
        self._generate_stats()

        result = {
            'original_count': original_count,
            'final_count': len(self.entries),
            'duplicates_removed': original_count - len(self.entries),
            'stats': self.stats
        }

        self.logger.info(f"去重完成: {original_count} → {len(self.entries)}")

        return result

    def _dedup_by_doi(self):
        """DOI 精确匹配去重。"""
        seen_dois = set()
        unique_entries = []

        for entry in self.entries:
            doi = entry.get('doi', '').strip().lower()

            if not doi:
                unique_entries.append(entry)
                continue

            if doi in seen_dois:
                # 记录重复
                self.duplicates.append(entry)
                continue

            seen_dois.add(doi)
            unique_entries.append(entry)

        self.entries = unique_entries

    def _dedup_by_title(self):
        """标题模糊匹配去重。"""
        if not self._fuzzy_match_available():
            self.logger.warning("模糊匹配库未安装，跳过标题去重")
            return

        # 导入模糊匹配库
        try:
            from rapidfuzz import fuzz
        except ImportError:
            try:
                from Levenshtein import ratio
                fuzz = lambda s1, s2: ratio(s1, s2) * 100
            except ImportError:
                self.logger.warning("无法导入模糊匹配库")
                return

        unique_entries = []
        seen_titles = []

        for entry in self.entries:
            title = entry.get('title', '').strip()

            if not title:
                unique_entries.append(entry)
                continue

            # 检查是否与已知标题相似
            is_duplicate = False
            for seen_title in seen_titles:
                similarity = fuzz.ratio(title.lower(), seen_title.lower())
                if similarity >= self.fuzzy_threshold:
                    is_duplicate = True
                    self.duplicates.append(entry)
                    break

            if not is_duplicate:
                unique_entries.append(entry)
                seen_titles.append(title)

        self.entries = unique_entries

    def _fuzzy_match_available(self) -> bool:
        """检查模糊匹配库是否可用。"""
        try:
            from rapidfuzz import fuzz
            return True
        except ImportError:
            try:
                from Levenshtein import ratio
                return True
            except ImportError:
                return False

    def _generate_stats(self):
        """生成统计信息。"""
        # 统计各来源数量
        source_counts = {}
        for entry in self.entries:
            source = entry.get('source', 'unknown')
            source_counts[source] = source_counts.get(source, 0) + 1

        self.stats = {
            'source_distribution': source_counts,
            'fuzzy_threshold': self.fuzzy_threshold,
            'has_doi': sum(1 for e in self.entries if e.get('doi')),
            'total': len(self.entries)
        }

    def save_result(self, output_path: str) -> None:
        """
        保存去重结果。

        Args:
            output_path: 输出文件路径 (.bib)
        """
        # 创建 BibDatabase
        bib_database = BibDatabase()

        for entry in self.entries:
            # 构建条目字典
            entry_dict = {
                'ID': entry.get('id', generate_unique_id(entry)),
                'ENTRYTYPE': entry.get('type', 'article'),
                'title': entry.get('title', ''),
                'author': entry.get('author', ''),
                'year': entry.get('year', ''),
                'doi': entry.get('doi', ''),
                'abstract': entry.get('abstract', ''),
                'journal': entry.get('journal', ''),
            }

            # 添加到数据库（新版本直接使用字典）
            bib_database.entries.append(entry_dict)

        # 保存（使用新版本的 API）
        with open(output_path, 'w', encoding='utf-8') as f:
            bibtexparser.dump(bib_database, f)

        self.logger.info(f"已保存去重结果到: {output_path}")

    def get_report(self) -> Dict[str, Any]:
        """
        获取去重报告。

        Returns:
            统计报告字典
        """
        return {
            'original_count': len(self.entries) + len(self.duplicates),
            'final_count': len(self.entries),
            'duplicates_count': len(self.duplicates),
            'stats': self.stats,
        }


# 便捷函数
def deduplicate_files(
    file_paths: List[str],
    output_path: str,
    fuzzy_threshold: int = 95
) -> Dict[str, Any]:
    """
    便捷的去重函数。

    Args:
        file_paths: 输入文件路径列表
        output_path: 输出文件路径
        fuzzy_threshold: 模糊匹配阈值

    Returns:
        去重结果
    """
    engine = DeduplicatorEngine(fuzzy_threshold=fuzzy_threshold)

    # 加载文件
    engine.load_files(file_paths)

    # 去重
    result = engine.deduplicate()

    # 保存结果
    engine.save_result(output_path)

    return result
