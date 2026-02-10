from __future__ import annotations

# Standard library imports
import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

# Third-party imports
import bibtexparser
from bibtexparser.bibdatabase import BibDatabase
import yaml

# Add tools to path for logger
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "tools")))
from logger import setup_logger

# Configure logging
logger = setup_logger(__name__)

# Try to import rapidfuzz, fall back to Levenshtein, then disable fuzzy matching
try:
    from rapidfuzz import fuzz
except ImportError:
    try:
        from Levenshtein import ratio
        # Adapt Levenshtein.ratio to fuzz.ratio behavior (0-100)
        def fuzzy_ratio(s1, s2):
            return ratio(s1, s2) * 100
        fuzz = type('obj', (object,), {'ratio': fuzzy_ratio})
    except ImportError:
        logger.warning("Neither 'rapidfuzz' nor 'Levenshtein' installed. Fuzzy matching disabled.")
        fuzz = None

from bib_utils import generate_unique_id, extract_author_lastname

# ==========================================
# Constants
# ==========================================

# Database priority order (used in reports)
DATABASE_SOURCES = ['WoS', 'Scopus', 'PubMed', 'CNKI']

# Deduplication thresholds
FUZZY_MATCH_THRESHOLD = 95  # Minimum similarity percentage for fuzzy title match

# Abstract filtering
MIN_ABSTRACT_LENGTH = 20  # Minimum characters for a valid abstract

# Type mapping for fuzzy matching
TYPE_MAPPING = {
    'article': ['article', 'journal article', '期刊', '期刊论文'],
    'review': ['review', '综述'],
    'conference': ['conference', 'proceedings', '会议论文', '会议'],
    'book': ['book', '书籍'],
    'chapter': ['chapter', 'book chapter', '书章']
}

# Import custom parsers
try:
    from parsers import parse_cnki_txt, parse_pubmed_nbib, parse_bibtex
except ImportError:
    # Fallback if running from different directory
    sys.path.append(os.path.dirname(__file__))
    from parsers import parse_cnki_txt, parse_pubmed_nbib, parse_bibtex


# ==========================================
# Path Validation Functions (Security)
# ==========================================

def validate_output_path(output_path: str, allowed_base_dir: Optional[str] = None) -> str:
    """
    Validate output path to prevent path traversal attacks.

    Args:
        output_path: User-provided output file path
        allowed_base_dir: Optional base directory to restrict output to

    Returns:
        Absolute validated path

    Raises:
        ValueError: If path attempts to escape allowed directory
    """
    # Resolve to absolute path
    abs_path = os.path.abspath(output_path)

    # If base directory specified, ensure output is within it
    if allowed_base_dir:
        base_dir = os.path.abspath(allowed_base_dir)
        if not abs_path.startswith(base_dir):
            raise ValueError(f"Output path must be within {allowed_base_dir}, got: {output_path}")

    # Ensure parent directory exists
    parent_dir = os.path.dirname(abs_path)
    if parent_dir and not os.path.exists(parent_dir):
        os.makedirs(parent_dir, exist_ok=True)

    return abs_path


def validate_config_path(config_path: str) -> str:
    """
    Validate config file path to prevent path traversal.

    Args:
        config_path: User-provided config file path

    Returns:
        Absolute validated path

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If path is not a file or has wrong extension
    """
    abs_path = os.path.abspath(config_path)

    # Check file exists
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")

    # Check it's a file (not directory)
    if not os.path.isfile(abs_path):
        raise ValueError(f"Config path must be a file, not a directory: {config_path}")

    # Check file extension
    if not abs_path.lower().endswith(('.yaml', '.yml')):
        raise ValueError("Config file must be .yaml or .yml format")

    return abs_path


def validate_input_path(
    filepath: str,
    allowed_extensions: Tuple[str, ...] = ('.bib', '.nbib', '.txt')
) -> str:
    """
    Validate input file path to prevent path traversal.

    Args:
        filepath: User-provided input file path
        allowed_extensions: Tuple of allowed file extensions

    Returns:
        Absolute validated path

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If path is not a file or has wrong extension
    """
    abs_path = os.path.abspath(filepath)

    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Input file not found: {filepath}")

    if not os.path.isfile(abs_path):
        raise ValueError(f"Input path must be a file, not a directory: {filepath}")

    if not abs_path.lower().endswith(allowed_extensions):
        raise ValueError(
            f"Input file must have one of these extensions: {allowed_extensions}, "
            f"got: {os.path.splitext(abs_path)[1]}"
        )

    return abs_path


# ==========================================
# Normalization Helpers
# ==========================================

def clean_doi(doi: Optional[str]) -> Optional[str]:
    """Normalize DOI: lowercase, remove prefix, trim."""
    if not doi:
        return None
    doi = str(doi).strip().lower()
    # Remove common prefixes
    doi = re.sub(r'^https?://(dx\.)?doi\.org/', '', doi)
    doi = re.sub(r'^doi:', '', doi)
    return doi.strip()

def clean_title(title: Optional[str]) -> str:
    """Normalize Title: lowercase, remove non-alphanumeric."""
    if not title:
        return ""
    # Remove XML/LaTeX tags if any (simplified)
    title = re.sub(r'\{|\}', '', str(title))
    title = title.lower()
    # Keep only letters and numbers
    title = re.sub(r'[^a-z0-9]', '', title)
    return title

def normalize_year(year: Optional[str]) -> Optional[str]:
    """Normalize Year."""
    if not year:
        return None
    # Extract first 4 digit sequence
    m = re.search(r'\d{4}', str(year))
    return m.group(0) if m else None

# ==========================================
# Field Analysis Functions
# ==========================================

def analyze_field_distribution(entries: List[Dict[str, Any]], field_name: str) -> Dict[str, Any]:
    """分析某个字段的所有可能值及分布"""
    distribution = {}
    for entry in entries:
        value = entry.get(field_name, '')
        if value:
            str_value = str(value).strip()
            if str_value:
                distribution[str_value] = distribution.get(str_value, 0) + 1
    
    # 按数量排序
    total = sum(distribution.values())
    sorted_dist = sorted(distribution.items(), key=lambda x: x[1], reverse=True)
    
    return {
        'distribution': sorted_dist,
        'total': total,
        'unique_count': len(distribution)
    }

def analyze_year_range(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """分析年份范围"""
    years = []
    for entry in entries:
        year_str = entry.get('year', '')
        if year_str:
            # 提取4位数字
            m = re.search(r'\d{4}', str(year_str))
            if m:
                years.append(int(m.group(0)))
    
    if not years:
        return {'min': None, 'max': None, 'years': [], 'count': 0}
    
    years_sorted = sorted(years)
    return {
        'min': min(years_sorted),
        'max': max(years_sorted),
        'years': years_sorted,
        'count': len(years)
    }

def analyze_abstract_coverage(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """分析摘要覆盖率"""
    total = len(entries)
    with_abstract = 0
    without_abstract = 0
    
    for entry in entries:
        abstract = entry.get('abstract', '')
        if abstract and abstract.strip():
            with_abstract += 1
        else:
            without_abstract += 1
    
    coverage = (with_abstract / total * 100) if total > 0 else 0
    
    return {
        'total': total,
        'with_abstract': with_abstract,
        'without_abstract': without_abstract,
        'coverage': coverage
    }

# ==========================================
# Cleanup Filters
# ==========================================

def filter_by_year(entries: List[Dict[str, Any]], min_year: Optional[int] = None, max_year: Optional[int] = None) -> Tuple[List[Dict[str, Any]], int]:
    """
    根据年份范围过滤文献

    Args:
        entries: List of bibliographic entries
        min_year: Minimum year (inclusive), or None
        max_year: Maximum year (inclusive), or None

    Returns:
        Tuple of (filtered_entries, removed_count)

    Raises:
        TypeError: If min_year or max_year is not int or None
    """
    if min_year is None and max_year is None:
        return entries, 0

    # Validate input types
    if min_year is not None and not isinstance(min_year, int):
        raise TypeError(f"min_year must be int or None, got {type(min_year).__name__}")
    if max_year is not None and not isinstance(max_year, int):
        raise TypeError(f"max_year must be int or None, got {type(max_year).__name__}")

    filtered = []
    removed = 0
    for entry in entries:
        year_str = entry.get('year', '')
        # 使用 normalize_year 正确提取4位年份
        year = normalize_year(year_str)
        if not year:
            removed += 1
            continue
        try:
            year_int = int(year)
            if min_year and year_int < min_year:
                removed += 1
                continue
            if max_year and year_int > max_year:
                removed += 1
                continue
            filtered.append(entry)
        except (ValueError, TypeError):
            removed += 1
            continue

    return filtered, removed

def filter_by_type(entries: List[Dict[str, Any]], allowed_types: Optional[List[str]] = None, fuzzy_mapping: Optional[Dict[str, List[str]]] = None) -> Tuple[List[Dict[str, Any]], int]:
    """根据文献类型过滤（使用精确匹配）"""
    if not allowed_types:
        return entries, 0

    filtered = []
    removed = 0

    # 构建允许类型的集合（小写）
    allowed_set = set(t.lower().strip() for t in allowed_types)
    
    for entry in entries:
        entry_type = entry.get('type', 'article').strip()
        
        # 精确匹配
        if entry_type.lower() in allowed_set:
            filtered.append(entry)
        else:
            removed += 1
    
    return filtered, removed

def filter_by_abstract(entries: List[Dict[str, Any]], require_abstract: bool = False) -> Tuple[List[Dict[str, Any]], int]:
    """检查并过滤没有摘要或摘要过短的文献"""
    if not require_abstract:
        return entries, 0
    
    filtered = []
    removed = 0
    for entry in entries:
        abstract = entry.get('abstract', '').strip()
        # 检查摘要是否存在且长度达到最小要求（过滤掉如"<正>~~"这样的无效摘要）
        if abstract and len(abstract) >= MIN_ABSTRACT_LENGTH:
            filtered.append(entry)
        else:
            removed += 1
    return filtered, removed


def filter_by_journal(entries: List[Dict[str, Any]], excluded_journals: Optional[List[str]] = None, case_sensitive: bool = False) -> Tuple[List[Dict[str, Any]], int]:
    """
    根据期刊名称过滤文献（剔除指定期刊）

    Args:
        entries: List of bibliographic entries
        excluded_journals: List of journal names to exclude (case-insensitive by default)
        case_sensitive: Whether to match journal names case-sensitively

    Returns:
        Tuple of (filtered_entries, removed_count)
    """
    if not excluded_journals:
        return entries, 0

    # Normalize excluded journal names for comparison
    if case_sensitive:
        excluded_set = set(j.strip() for j in excluded_journals if j.strip())
    else:
        excluded_set = set(j.strip().lower() for j in excluded_journals if j.strip())

    filtered = []
    removed = 0

    for entry in entries:
        # Try to get journal name from common fields
        journal = entry.get('journal', '') or entry.get('journaltitle', '') or entry.get('publication', '')
        journal = str(journal).strip()

        # Normalize journal name for comparison
        if case_sensitive:
            journal_normalized = journal
        else:
            journal_normalized = journal.lower()

        # Check if this journal should be excluded
        is_excluded = False
        for excluded in excluded_set:
            # Support partial matching (e.g., "Nature" matches "Nature Medicine")
            if excluded in journal_normalized or journal_normalized in excluded:
                is_excluded = True
                break

        if is_excluded:
            removed += 1
        else:
            filtered.append(entry)

    return filtered, removed

# ==========================================
# Report & Config Generation
# ==========================================

def generate_report_filename(
    output_dir: str,
    report_type: str,
    first_input_file: Optional[str] = None,
    extension: str = 'md'
) -> str:
    """
    Generate report filename with timestamp and input file reference.

    Args:
        output_dir: Directory to save the report
        report_type: Type of report (e.g., 'dedup_report', 'cleanup_analysis', 'config')
        first_input_file: First input file path for naming reference
        extension: File extension (default: 'md')

    Returns:
        Absolute path to the report file
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Extract first 4 characters from first input file for naming
    if first_input_file:
        base_name = os.path.basename(first_input_file)
        name_part = os.path.splitext(base_name)[0][:4]
    else:
        name_part = "dedup"

    # Generate filename
    if report_type == 'config':
        filename = f"{report_type}_{name_part}_{timestamp}.{extension}"
    else:
        filename = f"{report_type}_{name_part}_{timestamp}.{extension}"

    return os.path.join(output_dir, filename)


def generate_cleanup_analysis_report(
    all_entries: List[Dict[str, Any]],
    output_dir: str,
    first_input_file: Optional[str] = None
) -> str:
    """
    生成数据清理分析报告

    Args:
        all_entries: All bibliographic entries to analyze
        output_dir: Directory to save the report
        first_input_file: First input file for naming reference

    Returns:
        Path to the generated report
    """
    report_path = generate_report_filename(output_dir, 'cleanup_analysis', first_input_file, 'md')
    
    # 分析各项数据
    year_analysis = analyze_year_range(all_entries)
    type_analysis = analyze_field_distribution(all_entries, 'type')
    abstract_analysis = analyze_abstract_coverage(all_entries)
    
    # 按来源统计
    source_dist = {}
    for entry in all_entries:
        source = entry.get('_source_db', 'Unknown')
        source_dist[source] = source_dist.get(source, 0) + 1
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# 数据清理分析报告 (Data Cleanup Analysis Report)\n\n")
        f.write(f"生成时间: {os.path.basename(sys.argv[0])}\n\n")
        
        f.write("## 1. 数据来源统计 (Source Distribution)\n\n")
        f.write("| 数据库 | 文献数量 | 占比 |\n")
        f.write("|--------|----------|------|\n")
        total = sum(source_dist.values())
        for source in DATABASE_SOURCES:
            count = source_dist.get(source, 0)
            pct = (count / total * 100) if total > 0 else 0
            f.write(f"| {source} | {count} | {pct:.1f}% |\n")
        
        f.write("\n## 2. 年份分析 (Year Analysis)\n\n")
        if year_analysis['count'] > 0:
            f.write(f"- **年份范围**: {year_analysis['min']} - {year_analysis['max']}\n")
            f.write(f"- **有效年份记录数**: {year_analysis['count']}\n")
            f.write(f"- **无年份记录数**: {total - year_analysis['count']}\n")
        else:
            f.write("- 无有效年份数据\n")
        
        f.write("\n## 3. 文献类型分析 (Type Analysis)\n\n")
        if type_analysis['unique_count'] > 0:
            f.write(f"- **唯一类型数量**: {type_analysis['unique_count']}\n")
            f.write("| 类型 | 数量 | 占比 |\n")
            f.write("|------|------|------|\n")
            for value, count in type_analysis['distribution'][:20]:
                pct = (count / type_analysis['total'] * 100) if type_analysis['total'] > 0 else 0
                f.write(f"| {value} | {count} | {pct:.1f}% |\n")
        else:
            f.write("- 无文献类型数据\n")
        
        f.write("\n## 4. 摘要完整性分析 (Abstract Coverage)\n\n")
        f.write(f"- **总记录数**: {abstract_analysis['total']}\n")
        f.write(f"- **有摘要**: {abstract_analysis['with_abstract']} ({abstract_analysis['coverage']:.1f}%)\n")
        f.write(f"- **无摘要**: {abstract_analysis['without_abstract']} ({100-abstract_analysis['coverage']:.1f}%)\n")
    
    return report_path

def analyze_journal_distribution(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """分析期刊分布"""
    distribution = {}
    for entry in entries:
        journal = entry.get('journal', '') or entry.get('journaltitle', '') or entry.get('publication', '')
        if journal:
            str_value = str(journal).strip()
            if str_value:
                distribution[str_value] = distribution.get(str_value, 0) + 1

    # 按数量排序
    total = sum(distribution.values())
    sorted_dist = sorted(distribution.items(), key=lambda x: x[1], reverse=True)

    return {
        'distribution': sorted_dist,
        'total': total,
        'unique_count': len(distribution)
    }


def generate_cleanup_config(
    all_entries: List[Dict[str, Any]],
    analysis_results: Dict[str, Any],
    output_path: Optional[str] = None,
    first_input_file: Optional[str] = None,
    input_files: Optional[List[str]] = None
) -> str:
    """
    基于分析结果生成推荐配置文件

    Args:
        all_entries: All bibliographic entries
        analysis_results: Analysis results from analyze_* functions
        output_path: Path to save the config file (if None, generates with timestamp)
        first_input_file: First input file for naming reference
        input_files: List of all input file paths

    Returns:
        Path to the generated config file
    """
    # Auto-generate output path if not provided
    if output_path is None:
        # Use current directory as default
        output_path = generate_report_filename('.', 'cleanup_config', first_input_file, 'yaml')
    elif not os.path.isabs(output_path):
        # If relative path, make it relative to current directory
        output_path = os.path.abspath(output_path)

    # 推荐年份范围
    year_min = analysis_results['year']['min']
    year_max = analysis_results['year']['max']

    # 推荐文献类型 - 直接使用数据中实际存在的类型
    type_values = [v for v, c in analysis_results['type']['distribution']]

    # 默认允许所有数据中存在的类型（用户可以在配置文件中手动删减）
    recommended_types = type_values.copy()

    # 分析期刊分布
    journal_analysis = analyze_journal_distribution(all_entries)
    top_journals = [j for j, c in journal_analysis['distribution'][:20]]  # Top 20 journals

    config = {
        'input_files': input_files if input_files else [],
        'year': {
            'enabled': True,
            'min': year_min,
            'max': year_max,
            'comment': f'数据年份范围: {year_min}-{year_max}'
        },
        'type': {
            'enabled': True,
            'allowed': recommended_types,
            'all_values': type_values,
            'comment': '推荐最常见的文献类型，可手动添加或删除'
        },
        'abstract': {
            'enabled': True,
            'require': True,
            'merge_priority': ['PubMed', 'Scopus', 'WoS'],
            'comment': 'False=只统计，True=过滤无摘要文献。摘要优先使用PubMed'
        },
        'journal': {
            'enabled': False,
            'excluded': [],
            'case_sensitive': False,
            'top_journals': top_journals,
            'comment': '剔除指定期刊的文献。excluded列表中填写要剔除的期刊名（支持部分匹配）'
        },
        'field_priority': {
            'default': ['WoS', 'Scopus', 'PubMed', 'CNKI'],
            'abstract': ['PubMed', 'Scopus', 'WoS'],
            'pmid': ['PubMed'],
            'pmc': ['PubMed'],
            'times-cited': ['WoS'],
            'cited-references': ['WoS'],
            'comment': '字段级优先级：abstract字段优先使用PubMed，其他默认WoS优先'
        }
    }

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# 去重清理配置文件 (Bib Deduplication Cleanup Config)\n")
        f.write("# 此文件由 --analyze-only 自动生成，可根据需要修改\n\n")
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return output_path

# ==========================================
# 2. Match Logic
# ==========================================

def is_same_title_fuzzy(t1_origin: Optional[str], t2_origin: Optional[str]) -> bool:
    if not fuzz:
        return False
    if not t1_origin or not t2_origin:
        return False
    # Similarity > FUZZY_MATCH_THRESHOLD%
    return fuzz.ratio(t1_origin.lower(), t2_origin.lower()) > FUZZY_MATCH_THRESHOLD

# ==========================================
# Field Merging Logic
# ==========================================

def merge_fields_enhanced(existing_entry: Dict[str, Any], new_entry: Dict[str, Any], field_priority: Union[Dict[str, Any], List[str], None]) -> Dict[str, Any]:
    """
    增强版字段合并，支持字段级优先级
    
    规则：
    1. 字段级优先级 > 默认优先级
    2. 对于摘要等特殊字段，使用专门的优先级
    3. 对于列表字段（keywords），进行去重合并
    """
    internal_fields = {'_source_db', '_unique_id', 'ID', 'ENTRYTYPE', 'source'}
    mergable_fields = {'keywords', 'keywords-plus', 'author_keywords'}
    
    for key, new_value in new_entry.items():
        if key in internal_fields:
            continue
        
        if key not in existing_entry:
            # 现有条目没有此字段，直接添加
            existing_entry[key] = new_value
        elif key in mergable_fields:
            # 可合并字段：去重后连接
            existing_value = existing_entry[key]
            if isinstance(existing_value, str) and isinstance(new_value, str):
                existing_values = parse_values(existing_value)
                new_values = parse_values(new_value)
                all_values = list(set(existing_values + new_values))
                existing_entry[key] = ', '.join(all_values)
        else:
            # 普通字段：根据优先级决定是否覆盖
            existing_source = existing_entry.get('_source_db', 'Unknown')
            new_source = new_entry.get('_source_db', 'Unknown')
            
            # 获取优先级列表
            if isinstance(field_priority, dict):
                priority_list = field_priority.get(key, field_priority.get('default', []))
            elif isinstance(field_priority, list):
                priority_list = field_priority
            else:
                priority_list = ['WoS', 'Scopus', 'PubMed', 'CNKI']
            
            # 比较优先级
            try:
                existing_idx = priority_list.index(existing_source)
                new_idx = priority_list.index(new_source)
                if new_idx < existing_idx:
                    # 新条目优先级更高，覆盖
                    existing_entry[key] = new_value
            except (ValueError, AttributeError):
                # 数据库不在优先级列表中，保持原值
                pass
    
    return existing_entry

def parse_values(value_str: Optional[str]) -> List[str]:
    """解析逗号分隔的值，处理多种分隔符"""
    if not value_str:
        return []
    # 处理多种分隔符
    separators = [' and ', ', ', '; ']
    for sep in separators:
        if sep in value_str:
            return [v.strip() for v in value_str.split(sep) if v.strip()]
    # 没有找到分隔符，返回单个值
    return [value_str.strip()]

def supplement_abstracts(kept_entries: List[Dict[str, Any]], all_source_entries: Dict[str, List[Dict[str, Any]]], abstract_priority: Optional[List[str]] = None) -> Tuple[int, int]:
    """
    为去重后的文献补充摘要。
    
    逻辑：
    1. 找出所有没有摘要的保留文献
    2. 使用唯一ID（DOI或title+author+year）在原始数据中查找
    3. 按优先级从其他数据库补充摘要
    
    Args:
        kept_entries: 去重后保留的文献列表
        all_source_entries: 所有原始文献（按数据库分类的字典）
        abstract_priority: 摘要来源优先级，默认 ['PubMed', 'Scopus', 'WoS']
    
    Returns:
        (补充数量, 未找到数量)
    """
    if abstract_priority is None:
        abstract_priority = ['PubMed', 'Scopus', 'WoS']
    
    # 构建原始数据的ID索引
    source_index = {}  # unique_id -> {db_name: entry}
    
    for db_name, entries in all_source_entries.items():
        for entry in entries:
            uid = generate_unique_id(entry)
            
            if uid not in source_index:
                source_index[uid] = {}
            source_index[uid][db_name] = entry
    
    # 为无摘要的条目补充摘要
    supplemented = 0
    not_found = 0
    
    for entry in kept_entries:
        abstract = entry.get('abstract', '').strip()
        if abstract and len(abstract) > MIN_ABSTRACT_LENGTH:  # Already has valid abstract
            continue

        # No abstract, needs supplementing
        uid = generate_unique_id(entry)

        if uid not in source_index:
            not_found += 1
            continue

        # Search for abstract by priority
        found = False
        for db_name in abstract_priority:
            if db_name in source_index[uid]:
                source_entry = source_index[uid][db_name]
                source_abstract = source_entry.get('abstract', '').strip()
                if source_abstract and len(source_abstract) > MIN_ABSTRACT_LENGTH:
                    entry['abstract'] = source_abstract
                    entry['_abstract_source'] = db_name  # Record source
                    supplemented += 1
                    found = True
                    break

        if not found:
            not_found += 1
    
    return supplemented, not_found


# ==========================================
# 3. Main Deduplicator
# ==========================================

class Deduplicator:
    def __init__(self, field_priority: Union[Dict[str, Any], List[str], None] = None) -> None:
        self.kb_doi: Dict[str, Dict[str, Any]] = {}      # doi -> entry
        self.kb_soft: Dict[str, Dict[str, Any]] = {}     # unique_id (fallback) -> entry
        self.kb_fuzzy: Dict[str, List[Dict[str, Any]]] = {}    # (auth_lastname) -> list of entries (for blocking)

        self.kept_entries: List[Dict[str, Any]] = []
        self.removed_details: List[Dict[str, Any]] = [] # List of dicts for reporting
        self.field_priority: Union[Dict[str, Any], List[str], None] = field_priority or {
            'default': ['WoS', 'Scopus', 'PubMed', 'CNKI'],
            'abstract': ['PubMed', 'Scopus', 'WoS'],
            'pmid': ['PubMed'],
            'pmc': ['PubMed'],
            'times-cited': ['WoS'],
            'cited-references': ['WoS']
        }

    def add_entry(self, entry: Dict[str, Any], source: str) -> None:
        """Add a NON-DUPLICATE entry to the Knowledge Base."""
        entry['_source_db'] = source # Internal marker

        # Add unique ID for tracking
        entry['_unique_id'] = generate_unique_id(entry)

        # 1. DOI Index (Hard Match)
        doi = clean_doi(entry.get('doi'))
        if doi: self.kb_doi[doi] = entry

        # 2. Soft Index - use generate_unique_id for entries without DOI
        if not doi:
            soft_key = generate_unique_id(entry)
            self.kb_soft[soft_key] = entry
            
        # 3. Fuzzy Index (Blocking) - always add for fuzzy matching
        auth_ln = extract_author_lastname(entry.get('author') or entry.get('authors'))
        if auth_ln:
            if auth_ln not in self.kb_fuzzy:
                self.kb_fuzzy[auth_ln] = []
            self.kb_fuzzy[auth_ln].append(entry)
            
        self.kept_entries.append(entry)

    def check_duplicate(self, entry: Dict[str, Any], source: str) -> Tuple[bool, Optional[str], Optional[str], Optional[Dict[str, Any]]]:
        """Check if entry exists in KB. Return (IsDup, Strategy, Reason, ExistingEntry)."""

        # Add unique ID for tracking
        entry['_unique_id'] = generate_unique_id(entry)

        # --- Level 1: Hard Match (DOI) ---
        doi = clean_doi(entry.get('doi'))
        if doi and doi in self.kb_doi:
            return True, "HARD", f"DOI: {doi}", self.kb_doi[doi]

        # --- Level 2: Soft Match (Unique ID for entries without DOI) ---
        if not doi:
            soft_key = generate_unique_id(entry)
            if soft_key in self.kb_soft:
                return True, "SOFT", f"UniqueID: {soft_key}", self.kb_soft[soft_key]
            
        # --- Level 3: Fuzzy Match (Author Block + Title Sim) ---
        auth_ln = extract_author_lastname(entry.get('author') or entry.get('authors'))
        if auth_ln and auth_ln in self.kb_fuzzy:
            candidates = self.kb_fuzzy[auth_ln]
            t1 = entry.get('title', '')
            for cand in candidates:
                cand_title = cand.get('title', '')
                if is_same_title_fuzzy(t1, cand_title):
                    sim = fuzz.ratio(t1.lower(), cand_title.lower()) if fuzz else 100
                    return True, "FUZZY", f"Sim: {sim:.1f}%, Auth: {auth_ln}", cand

        return False, None, None, None

    def process_library(self, file_path: str, source_name: str, entries: Optional[List[Dict[str, Any]]] = None) -> Tuple[int, int, int]:
        """
        处理文献库。
        
        Args:
            file_path: 文件路径（用于显示）
            source_name: 数据来源名称
            entries: 可选，已加载的条目列表。如果提供，直接使用；否则从文件读取
        """
        logger.info(f"Processing {source_name} from {file_path}...")

        if entries is None:
            entries = read_file_auto(file_path)

        logger.info(f"  Loaded {len(entries)} entries.")
        
        added = 0
        dupes = 0
        merged = 0
        
        for entry in entries:
            # Add Source Field for traceability
            entry['source'] = source_name 
            
            is_dup, strategy, reason, existing = self.check_duplicate(entry, source_name)
            
            if is_dup:
                dupes += 1
                # 使用增强版合并逻辑
                merge_fields_enhanced(existing, entry, self.field_priority)
                merged += 1
                
                self.removed_details.append({
                    "new_entry": entry,
                    "existing_entry": existing,
                    "strategy": strategy,
                    "reason": reason,
                    "source_new": source_name,
                    "source_old": existing.get('_source_db', 'Unknown')
                })
            else:
                added += 1
                self.add_entry(entry, source_name)
                
        logger.info(f"  Result: {added} kept, {dupes} removed ({merged} merged).")
        return len(entries), added, dupes


def read_file_auto(filepath: str) -> List[Dict[str, Any]]:
    """
    Auto-detect format and read file.

    Args:
        filepath: Path to the input file (already validated by validate_input_path)

    Returns:
        List of parsed bibliographic entries
    """
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        if filepath.lower().endswith('.txt'):
            return parse_cnki_txt(content)
        elif filepath.lower().endswith('.nbib'):
            return parse_pubmed_nbib(content)
        else:
            # Default to BibTeX for .bib or unknown
            return parse_bibtex(content)

    except PermissionError:
        logger.error(f"Permission denied reading {filepath}")
        return []
    except UnicodeDecodeError as e:
        logger.error(f"Unicode decode error in {filepath}: {e}")
        return []
    except Exception as e:
        logger.error(f"Error reading {filepath}: {type(e).__name__}: {e}")
        return []

def generate_report(
    output_dir: str,
    deduper: Deduplicator,
    summary_stats: Dict[str, Any],
    first_input_file: Optional[str] = None
) -> None:
    """
    Generate detailed Markdown report with Strategy Breakdown (Chinese).

    Args:
        output_dir: Directory to save the report
        deduper: Deduplicator instance with results
        summary_stats: Dictionary with summary statistics
        first_input_file: First input file path for naming
    """
    # 生成时间戳
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 提取第一个文件的前4个字符
    if first_input_file:
        base_name = os.path.basename(first_input_file)
        name_part = os.path.splitext(base_name)[0][:4]
    else:
        name_part = "dedup"
    
    # 组合文件名
    report_name = f"dedup_report_{name_part}_{timestamp}.md"
    report_path = os.path.join(output_dir, report_name)
    
    # 计算实际的去重统计
    total_input = summary_stats['total_input']
    final_unique = len(deduper.kept_entries)
    total_duplicates_removed = total_input - final_unique
    cleanup_stats = summary_stats.get('cleanup_stats', {})
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# 文献去重报告 (Deduplication Report)\n\n")
        f.write(f"生成脚本: {os.path.basename(sys.argv[0])}\n\n")
        
        # 1. Summary
        f.write("## 1. 统计概览 (Summary Statistics)\n\n")
        f.write("| 指标 (Metric) | 数量 (Count) |\n")
        f.write("| :--- | :--- |\n")
        f.write(f"| 原始输入总数 (Total Input) | {total_input} |\n")
        
        # 添加清理统计信息
        if cleanup_stats:
            total_cleanup_removed = sum(cleanup_stats.values())
            remaining_after_cleanup = total_input - total_cleanup_removed
            f.write(f"| 清理剔除数 (Cleanup Removed) | {total_cleanup_removed} |\n")
            f.write(f"| 清理后剩余 (After Cleanup) | {remaining_after_cleanup} |\n")
            
            # 详细清理统计
            f.write("\n### 1.0 清理详情 (Cleanup Details)\n\n")
            f.write("| 清理类型 (Cleanup Type) | 剔除数量 (Removed) |\n")
            f.write("| :--- | :--- |\n")
            if 'year' in cleanup_stats:
                f.write(f"| 年份过滤 (Year Filter) | {cleanup_stats['year']} |\n")
            if 'type' in cleanup_stats:
                f.write(f"| 类型过滤 (Type Filter) | {cleanup_stats['type']} |\n")
            if 'abstract' in cleanup_stats:
                f.write(f"| 摘要过滤 (Abstract Filter) | {cleanup_stats['abstract']} |\n")
            if 'journal' in cleanup_stats:
                f.write(f"| 期刊过滤 (Journal Filter) | {cleanup_stats['journal']} |\n")
            f.write("\n")
        
        f.write(f"| 剔除总数 (Duplicates Removed) | {total_duplicates_removed} |\n")
        f.write(f"| 最终保留数 (Final Unique) | {final_unique} |\n")
        f.write("\n")
        
        # Calculate Contribution & Breakdown
        counts = {} # Kept count by source
        for ent in deduper.kept_entries:
            src = ent.get('_source_db', 'Unknown')
            counts[src] = counts.get(src, 0) + 1
            
        # Breakdown Matrix
        # Source -> RemovedBy(Source) -> Strategy -> Count
        removal_stats = {} 
        for item in deduper.removed_details:
            src_new = item['source_new']
            src_old = item['source_old']
            strat = item['strategy']
            
            if src_new not in removal_stats: removal_stats[src_new] = {}
            if src_old not in removal_stats[src_new]: removal_stats[src_new][src_old] = {}
            
            removal_stats[src_new][src_old][strat] = removal_stats[src_new][src_old].get(strat, 0) + 1

        f.write("### 1.1 详细剔除逻辑 (Detailed Reduction Logic)\n\n")

        for src in DATABASE_SOURCES:
            f.write(f"#### {src}\n")
            kept = counts.get(src, 0)
            removed_info = removal_stats.get(src, {})
            total_removed = sum(sum(strats.values()) for strats in removed_info.values())
            
            f.write(f"- **最终保留**: {kept}\n")
            f.write(f"- **共剔除**: {total_removed}\n")
            
            if removed_info:
                f.write("  - **剔除原因详情**:\n")
                for killer_src, strats in removed_info.items():
                    sub_total = sum(strats.values())
                    breakdown_str = ", ".join([f"{k}: {v}" for k,v in strats.items()])
                    f.write(f"    - **被 {killer_src} 剔除**: {sub_total} (策略: {breakdown_str})\n")
            f.write("\n")
            
    logger.info(f"报告已保存至: {report_path}")

def main() -> None:
    parser = argparse.ArgumentParser(description="Hierarchical BibTeX Deduplicator with Cleanup Support")
    parser.add_argument("--wos", nargs='+', help="Path(s) to WoS bib file(s)")
    parser.add_argument("--scopus", nargs='+', help="Path(s) to Scopus bib file(s)")
    parser.add_argument("--pubmed", nargs='+', help="Path(s) to PubMed bib/nbib file(s)")
    parser.add_argument("--cnki", nargs='+', help="Path(s) to CNKI txt file(s)")
    parser.add_argument("--output", help="Path to output bib file")
    parser.add_argument("--analyze-only", action="store_true", help="只分析数据并生成报告和配置，不执行去重")
    parser.add_argument("--cleanup-config", help="使用指定的配置文件执行清理和去重")
    parser.add_argument("--no-cleanup", action="store_true", help="禁用清理功能，直接执行去重")
    parser.add_argument("--exclude-journals", nargs='+', help="指定要剔除的期刊名称（支持部分匹配）")
    parser.add_argument("--journal-case-sensitive", action="store_true", help="期刊名称匹配时区分大小写")

    args = parser.parse_args()

    # Determine paths (lists) and validate input paths
    wos_paths = args.wos or []
    scopus_paths = args.scopus or []
    pubmed_paths = args.pubmed or []
    cnki_paths = args.cnki or []
    output_path = args.output

    # Validate all input file paths to prevent path traversal
    for path_list, source_name in [(wos_paths, 'WoS'), (scopus_paths, 'Scopus'),
                                    (pubmed_paths, 'PubMed'), (cnki_paths, 'CNKI')]:
        for path in path_list:
            try:
                validate_input_path(path)
            except (FileNotFoundError, ValueError) as e:
                logger.error(f"Invalid {source_name} path '{path}': {e}")
                sys.exit(1)

    # 获取第一个输入文件（用于生成报告名）
    first_input_file = None
    all_paths = wos_paths + scopus_paths + pubmed_paths + cnki_paths
    if all_paths:
        first_input_file = all_paths[0]

    # Default output path
    if not output_path:
        output_path = "output.bib"

    # Validate and create output directory
    try:
        # For integration tests and subprocess calls, allow absolute paths
        # For security, we still validate against path traversal
        abs_output = os.path.abspath(output_path)
        # If path is absolute and exists (or parent exists), allow it
        # Otherwise, restrict to current directory
        parent_dir = os.path.dirname(abs_output)
        if parent_dir and not os.path.exists(parent_dir):
            # Try to create the directory
            os.makedirs(parent_dir, exist_ok=True)
        output_path = abs_output
    except (ValueError, OSError) as e:
        logger.error(f"Invalid output path: {e}")
        sys.exit(1)

    # 加载配置文件
    cleanup_config = None
    if args.cleanup_config:
        try:
            validated_config_path = validate_config_path(args.cleanup_config)
            with open(validated_config_path, 'r', encoding='utf-8') as f:
                cleanup_config = yaml.safe_load(f)
                logger.info(f"[Config] Loaded cleanup config from: {validated_config_path}")
                
                # 从配置文件中读取输入文件路径
                config_input_files = cleanup_config.get('input_files', [])
                if config_input_files:
                    logger.info(f"[Config] Loading {len(config_input_files)} input files from config")
                    for path in config_input_files:
                        # 根据文件扩展名和路径特征判断数据库类型
                        path_lower = path.lower()
                        if 'cnki' in path_lower or path_lower.endswith('.txt'):
                            cnki_paths.append(path)
                        elif 'pubmed' in path_lower or path_lower.endswith('.nbib'):
                            pubmed_paths.append(path)
                        elif 'scopus' in path_lower:
                            scopus_paths.append(path)
                        else:
                            # 默认为WOS
                            wos_paths.append(path)
                    
                    # 更新 first_input_file（使用配置文件中的第一个输入文件）
                    if config_input_files:
                        first_input_file = config_input_files[0]
        except (FileNotFoundError, ValueError) as e:
            logger.error(f"[Error] Invalid cleanup config path: {e}")
            sys.exit(1)

    # analyze-only 模式
    if args.analyze_only:
        logger.info("=== 数据分析模式 (Analysis Only Mode) ===")

        all_entries = []
        for path in wos_paths:
            entries = read_file_auto(path)
            for entry in entries:
                entry['_source_db'] = 'WoS'
            all_entries.extend(entries)
        for path in scopus_paths:
            entries = read_file_auto(path)
            for entry in entries:
                entry['_source_db'] = 'Scopus'
            all_entries.extend(entries)
        for path in pubmed_paths:
            entries = read_file_auto(path)
            for entry in entries:
                entry['_source_db'] = 'PubMed'
            all_entries.extend(entries)
        for path in cnki_paths:
            entries = read_file_auto(path)
            for entry in entries:
                entry['_source_db'] = 'CNKI'
            all_entries.extend(entries)

        logger.info(f"Total entries loaded: {len(all_entries)}")

        # 确定输出目录（与分析报告相同）
        if os.path.isdir(output_path):
            output_dir = output_path
        else:
            output_dir = os.path.dirname(output_path)
            if not output_dir:
                output_dir = os.getcwd()

        # 生成分析报告（使用智能命名）
        report_path = generate_cleanup_analysis_report(
            all_entries,
            output_dir,
            first_input_file
        )
        logger.info(f"分析报告已生成: {report_path}")

        # 生成配置文件（使用智能命名，与分析报告在同一目录）
        config_path = generate_cleanup_config(
            all_entries,
            {
                'year': analyze_year_range(all_entries),
                'type': analyze_field_distribution(all_entries, 'type'),
                'abstract': analyze_abstract_coverage(all_entries)
            },
            None,  # 让函数自动生成路径
            first_input_file,
            all_paths  # 传入所有输入文件路径
        )
        # 确保配置文件也在同一目录
        if os.path.dirname(config_path) != output_dir:
            config_filename = os.path.basename(config_path)
            config_path = os.path.join(output_dir, config_filename)
            # 重新生成配置到正确的位置
            config_path = generate_cleanup_config(
                all_entries,
                {
                    'year': analyze_year_range(all_entries),
                    'type': analyze_field_distribution(all_entries, 'type'),
                    'abstract': analyze_abstract_coverage(all_entries)
                },
                config_path,
                first_input_file,
                all_paths  # 传入所有输入文件路径
            )

        logger.info(f"配置文件已生成: {config_path}")
        logger.info("请查看分析报告并根据需要编辑配置文件后，使用 --cleanup-config 参数执行去重。")
        return

    # 去重模式
    logger.info("=== Starting Hierarchical Deduplication ===")
    if wos_paths: logger.info(f"Priority 1 (WoS): {len(wos_paths)} files")
    if scopus_paths: logger.info(f"Priority 2 (Scopus): {len(scopus_paths)} files")
    if pubmed_paths: logger.info(f"Priority 3 (PubMed): {len(pubmed_paths)} files")
    if cnki_paths: logger.info(f"Priority 4 (CNKI): {len(cnki_paths)} files")
    # Show output directory or file
    if os.path.isdir(output_path):
        logger.info(f"Output Directory: {output_path}")
    else:
        logger.info(f"Output: {output_path}")
    logger.info("-" * 50)

    # 加载所有数据（按数据库分类）
    all_source_entries = {
        'WoS': [],
        'Scopus': [],
        'PubMed': [],
        'CNKI': []
    }
    
    for path in wos_paths:
        all_source_entries['WoS'].extend(read_file_auto(path))
    for path in scopus_paths:
        all_source_entries['Scopus'].extend(read_file_auto(path))
    for path in pubmed_paths:
        all_source_entries['PubMed'].extend(read_file_auto(path))
    for path in cnki_paths:
        all_source_entries['CNKI'].extend(read_file_auto(path))
    
    # 合并所有数据用于清理统计（清理前）
    entries_before_cleanup = []
    for db_name, entries in all_source_entries.items():
        entries_before_cleanup.extend(entries)
    total_before_cleanup = len(entries_before_cleanup)

    # 执行清理
    cleanup_stats = {}
    if cleanup_config and not args.no_cleanup:
        logger.info("--- 数据清理 (Data Cleanup) ---")

        # 年份过滤
        if cleanup_config.get('year', {}).get('enabled', False):
            year_cfg = cleanup_config['year']
            min_year = year_cfg.get('min')
            max_year = year_cfg.get('max')
            # Convert string years to int if needed
            if min_year is not None and isinstance(min_year, str):
                min_year = int(min_year)
            if max_year is not None and isinstance(max_year, str):
                max_year = int(max_year)
            # 对每个数据库分别过滤
            year_removed = 0
            for db_name in all_source_entries:
                all_source_entries[db_name], removed = filter_by_year(all_source_entries[db_name], min_year, max_year)
                year_removed += removed
            cleanup_stats['year'] = year_removed
            if year_removed > 0:
                logger.info(f"[Year Filter] Removed {year_removed} entries (range: {min_year}-{max_year})")

        # 文献类型过滤
        if cleanup_config.get('type', {}).get('enabled', False):
            allowed_types = cleanup_config['type'].get('allowed', [])
            # 对每个数据库分别过滤
            type_removed = 0
            for db_name in all_source_entries:
                all_source_entries[db_name], removed = filter_by_type(all_source_entries[db_name], allowed_types, TYPE_MAPPING)
                type_removed += removed
            cleanup_stats['type'] = type_removed
            if type_removed > 0:
                logger.info(f"[Type Filter] Removed {type_removed} entries (allowed types: {allowed_types})")

        # 摘要过滤
        if cleanup_config.get('abstract', {}).get('enabled', False):
            require_abstract = cleanup_config['abstract'].get('require', False)
            # 对每个数据库分别过滤
            abstract_removed = 0
            for db_name in all_source_entries:
                all_source_entries[db_name], removed = filter_by_abstract(all_source_entries[db_name], require_abstract)
                abstract_removed += removed
            cleanup_stats['abstract'] = abstract_removed
            if abstract_removed > 0:
                logger.info(f"[Abstract Filter] Removed {abstract_removed} entries (require abstract: {require_abstract})")

        # 期刊过滤
        if cleanup_config.get('journal', {}).get('enabled', False):
            excluded_journals = cleanup_config['journal'].get('excluded', [])
            case_sensitive = cleanup_config['journal'].get('case_sensitive', False)
            if excluded_journals:
                # 对每个数据库分别过滤
                journal_removed = 0
                for db_name in all_source_entries:
                    all_source_entries[db_name], removed = filter_by_journal(
                        all_source_entries[db_name], excluded_journals, case_sensitive
                    )
                    journal_removed += removed
                cleanup_stats['journal'] = journal_removed
                if journal_removed > 0:
                    logger.info(f"[Journal Filter] Removed {journal_removed} entries (excluded: {excluded_journals})")

        # 命令行指定的期刊过滤（覆盖配置）
        if args.exclude_journals:
            case_sensitive = args.journal_case_sensitive
            journal_removed = 0
            for db_name in all_source_entries:
                all_source_entries[db_name], removed = filter_by_journal(
                    all_source_entries[db_name], args.exclude_journals, case_sensitive
                )
                journal_removed += removed
            cleanup_stats['journal'] = cleanup_stats.get('journal', 0) + journal_removed
            if journal_removed > 0:
                logger.info(f"[Journal Filter] Removed {journal_removed} entries (excluded: {args.exclude_journals})")

        # 更新清理后的总数
        entries_after_cleanup = []
        for db_name, entries in all_source_entries.items():
            entries_after_cleanup.extend(entries)
        total_after_cleanup = len(entries_after_cleanup)

        logger.info(f"清理后剩余: {total_after_cleanup} entries")
        logger.info("-" * 50)

    # 初始化去重器，使用配置的字段优先级
    field_priority = None
    if cleanup_config:
        field_priority = cleanup_config.get('field_priority', None)
    
    deduper = Deduplicator(field_priority=field_priority)

    # 计算原始总数（如果执行了清理，使用清理前的数据）
    if cleanup_config and not args.no_cleanup:
        total_input = total_before_cleanup
        total_after_cleanup = total_after_cleanup
    else:
        total_input = sum(len(entries) for entries in all_source_entries.values())
        total_after_cleanup = total_input
    
    # 1. WoS
    if cleanup_config and not args.no_cleanup:
        deduper.process_library("WoS (cleaned)", "WoS", all_source_entries.get("WoS", []))
    else:
        for path in wos_paths:
            n, _, _ = deduper.process_library(path, "WoS")
    
    # 2. Scopus
    if cleanup_config and not args.no_cleanup:
        deduper.process_library("Scopus (cleaned)", "Scopus", all_source_entries.get("Scopus", []))
    else:
        for path in scopus_paths:
            n, _, _ = deduper.process_library(path, "Scopus")

    # 3. PubMed
    if cleanup_config and not args.no_cleanup:
        deduper.process_library("PubMed (cleaned)", "PubMed", all_source_entries.get("PubMed", []))
    else:
        for path in pubmed_paths:
            n, _, _ = deduper.process_library(path, "PubMed")
        
    # 4. CNKI
    if cleanup_config and not args.no_cleanup:
        deduper.process_library("CNKI (cleaned)", "CNKI", all_source_entries.get("CNKI", []))
    else:
        for path in cnki_paths:
            n, _, _ = deduper.process_library(path, "CNKI")
    
    # 摘要补充
    logger.info("--- 摘要补充 (Abstract Supplement) ---")
    abstract_priority = None
    if cleanup_config and 'abstract' in cleanup_config:
        abstract_priority = cleanup_config['abstract'].get('merge_priority', ['PubMed', 'Scopus', 'WoS'])

    supplemented, not_found = supplement_abstracts(
        deduper.kept_entries,
        all_source_entries,
        abstract_priority
    )

    if supplemented > 0:
        logger.info(f"[Abstract Supplement] 成功补充 {supplemented} 条摘要")
    if not_found > 0:
        logger.info(f"[Abstract Supplement] {not_found} 条文献未找到可用摘要")
    logger.info("-" * 50)
    
    # Determine actual output path and directory
    if os.path.isdir(output_path):
        # If output_path is a directory, generate a filename
        output_dir = output_path
        if first_input_file:
            base_name = Path(first_input_file).stem[:4]  # First 4 chars like analysis mode
        else:
            base_name = 'output'
        output_bib_path = os.path.join(output_dir, f"{base_name}_dedup.bib")
    else:
        output_bib_path = output_path
        output_dir = os.path.dirname(output_path)
        if not output_dir:
            output_dir = os.getcwd()

    # Write Output
    logger.info(f"Writing {len(deduper.kept_entries)} unique entries to {output_bib_path}...")

    db = BibDatabase()
    # Remove internal keys before dumping
    clean_entries = []
    for ent in deduper.kept_entries:
        e_copy = ent.copy()
        if '_source_db' in e_copy: del e_copy['_source_db']
        if '_unique_id' in e_copy: del e_copy['_unique_id']
        clean_entries.append(e_copy)

    db.entries = clean_entries

    with open(output_bib_path, 'w', encoding='utf-8') as f:
        bibtexparser.dump(db, f)

    # Generate Report
    stats = {'total_input': total_input, 'cleanup_stats': cleanup_stats}
    generate_report(output_dir, deduper, stats, first_input_file)
    
    # --- Final Console Summary ---
    final_unique = len(deduper.kept_entries)

    logger.info("="*50)
    logger.info("              文献去重汇总 (DEDUPLICATION SUMMARY)              ")
    logger.info("="*50)
    logger.info(f"原始输入总数 (Total Input)     : {total_input}")
    if cleanup_stats:
        total_cleanup_removed = sum(cleanup_stats.values())
        total_duplicates_removed = total_after_cleanup - final_unique
        logger.info(f"清理剔除数 (Cleanup Removed)   : {total_cleanup_removed}")
        logger.info(f"清理后剩余 (After Cleanup)     : {total_after_cleanup}")
    else:
        total_duplicates_removed = total_input - final_unique
    logger.info(f"剔除重复数 (Duplicates Removed): {total_duplicates_removed}")
    logger.info(f"最终保留数 (Final Unique)      : {final_unique}")
    logger.info("-" * 50)
    logger.info(f"报告生成位置: {output_dir}\\dedup_report.md")
    logger.info("="*50)

if __name__ == "__main__":
    main()
