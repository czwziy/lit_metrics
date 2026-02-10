from __future__ import annotations

from typing import Optional, Dict, Union, List
import re


def get_id_type(entry: Dict[str, str]) -> str:
    """
    确定条目的ID类型。

    Args:
        entry: 包含 bibliographic 字段的字典

    Returns:
        str: 'doi' 如果有DOI，否则返回 'generated'
    """
    return "doi" if entry.get("doi", "").strip() else "generated"


def extract_author_lastname(author_field: Optional[str]) -> str:
    """
    提取第一作者姓氏的金标准函数。

    支持两种格式：
    1. "Last, First" -> 返回 "Last"
    2. "First Last" -> 返回 "Last" (最后一个词)

    Args:
        author_field: 作者字段字符串

    Returns:
        str: 作者姓氏（小写）
    """
    if not author_field:
        return "unknown"

    # 分割多个作者（BibTeX 格式使用 " and "）
    authors = author_field.split(" and ")
    first_author = authors[0].strip()

    # 处理 "Last, First" 格式
    if "," in first_author:
        return first_author.split(",")[0].strip().lower()

    # 处理 "First Last" 格式 - 取最后一个词作为姓氏
    parts = first_author.split()
    return parts[-1].strip().lower() if parts else "unknown"


def generate_unique_id(
    entry: Dict[str, str], return_components: bool = False
) -> Union[str, Dict[str, str]]:
    """
    生成唯一ID的金标准函数。

    Priority:
    1. DOI (if available)
    2. Combination of title (first 50 chars), first author's last name, and year

    Args:
        entry: A dictionary containing bibliographic fields (doi, title, author, year)
        return_components: 如果为 True，返回包含所有组件的字典

    Returns:
        str: 唯一标识符字符串，或
        dict: 如果 return_components=True，返回包含所有组件的字典
              {
                  'id': 唯一ID,
                  'doi': DOI（如果有）,
                  'author_lastname': 第一作者姓氏,
                  'year': 年份,
                  'title_prefix': 标题前50个字符
              }
    """
    doi = entry.get("doi", "").strip()
    if doi:
        doi_lower = doi.lower()
        if return_components:
            return {
                "id": doi_lower,
                "doi": doi_lower,
                "author_lastname": extract_author_lastname(entry.get("author", "")),
                "year": entry.get("year", "").strip(),
                "title_prefix": entry.get("title", "")[:50],
            }
        return doi_lower

    # 无DOI时，使用 title + author_lastname + year
    title = entry.get("title", "").strip()
    author = entry.get("author", "").strip()
    year = entry.get("year", "").strip()

    # Sanitize title to remove commas and other illegal characters for BibTeX keys
    # Keep strings, numbers, hyphens, underscores, and unicode characters (like Chinese)
    safe_title = re.sub(r"[^\w\u4e00-\u9fa5\-_]", "", title[:50]).lower()

    author_lastname = extract_author_lastname(author)
    unique_id = f"{safe_title}_{author_lastname}_{year.lower()}"

    if return_components:
        return {
            "id": unique_id,
            "doi": "",
            "author_lastname": author_lastname,
            "year": year.lower(),
            "title_prefix": title[:50].lower(),
        }

    return unique_id
