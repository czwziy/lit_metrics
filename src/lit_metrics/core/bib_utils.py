"""
Bibliographic utilities for lit_metrics.

Provides functions for processing bibliographic entries:
- ID generation (DOI-based or composite)
- Author name extraction
"""

from __future__ import annotations

from typing import Optional, Dict, Union, List
import re


def get_id_type(entry: Dict[str, str]) -> str:
    """
    Determine the ID type of an entry.

    Args:
        entry: Dictionary containing bibliographic fields

    Returns:
        str: 'doi' if DOI exists, otherwise 'generated'
    """
    return "doi" if entry.get("doi", "").strip() else "generated"


def extract_author_lastname(author_field: Optional[str]) -> str:
    """
    Extract the first author's last name.

    Supports two formats:
    1. "Last, First" -> Returns "Last"
    2. "First Last" -> Returns "Last" (last word)

    Args:
        author_field: Author field string

    Returns:
        str: Author last name (lowercase)
    """
    if not author_field:
        return "unknown"

    # Split multiple authors (BibTeX format uses " and ")
    authors = author_field.split(" and ")
    first_author = authors[0].strip()

    # Handle "Last, First" format
    if "," in first_author:
        return first_author.split(",")[0].strip().lower()

    # Handle "First Last" format - take last word as last name
    parts = first_author.split()
    return parts[-1].strip().lower() if parts else "unknown"


def generate_unique_id(
    entry: Dict[str, str], return_components: bool = False
) -> Union[str, Dict[str, str]]:
    """
    Generate a unique identifier for a bibliographic entry.

    Priority:
    1. DOI (if available)
    2. Combination of title (first 50 chars), first author's last name, and year

    Args:
        entry: Dictionary containing bibliographic fields (doi, title, author, year)
        return_components: If True, returns dictionary with all components

    Returns:
        str: Unique identifier string, or
        dict: If return_components=True, returns dictionary with all components
              {
                  'id': unique ID,
                  'doi': DOI (if available),
                  'author_lastname': first author's last name,
                  'year': year,
                  'title_prefix': first 50 chars of title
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

    # No DOI: use title + author_lastname + year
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
