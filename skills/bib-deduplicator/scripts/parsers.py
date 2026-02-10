from __future__ import annotations

# Standard library imports
import logging
import os
import re
import sys
from typing import Any, Dict, List, Optional

# Third-party imports
import bibtexparser
from bibtexparser.bparser import BibTexParser

# Configure logging
logger = logging.getLogger(__name__)

# Add tools to path for importing bib_utils
try:
    tools_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
    sys.path.append(tools_path)
    from bib_utils import extract_author_lastname, generate_unique_id
except ImportError:
    # Fallback: try importing from parent directory
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    try:
        from bib_utils import extract_author_lastname, generate_unique_id
    except ImportError as e:
        logger.error(f"Could not import bib_utils. Please ensure it's available: {e}")
        raise

def parse_cnki_txt(content: str) -> List[Dict[str, Any]]:
    """
    Parse CNKI .txt format (Key-Value pairs).
    Example:
    SrcDatabase-来源库: 期刊
    Title-题名: ...
    Author-作者: ...
    """
    entries = []
    current_entry = {}
    
    # Split by double newlines or specific separators if needed. 
    # CNKI export usually separates entries by empty lines.
    # However, the provided example shows a continuous block for one entry.
    # We will assume entries are separated by at least one empty line.
    
    lines = content.splitlines()
    for line in lines:
        line = line.strip()
        if not line:
            if current_entry:
                entries.append(current_entry)
                current_entry = {}
            continue
            
        # Parse Key-Value: "Key-Name: Value"
        match = re.match(r"^([^:]+):(.*)$", line)
        if match:
            raw_key = match.group(1).strip()
            value = match.group(2).strip()
            
            # Map keys based on field_mapping.md
            key_map = {
                "Title-题名": "title",
                "Author-作者": "author",
                "Organ-单位": "affiliation",
                "Source-文献来源": "journal",
                "Keyword-关键词": "keywords",
                "Summary-摘要": "abstract",
                "PubTime-发表时间": "date", # Need to extract year
                "Year-年": "year",
                "Volume-卷": "volume",
                "Period-期": "number",
                "PageCount-页码": "pages",
                "DOI-DOI": "doi",
                "Fund-基金": "funding_text",
                "ISSN-国际标准刊号": "issn"
            }
            
            # Handle keys that might vary slightly or just use the prefix
            mapped_key = None
            for k, v in key_map.items():
                if raw_key.startswith(k.split('-')[0]):
                    mapped_key = v
                    break
            
            if mapped_key:
                # Special handling
                if mapped_key == "author":
                    # CNKI authors are "A;B;C", convert to "A and B and C" for BibTeX or keep list
                    # Standard BibTeX uses " and "
                    value = value.replace(";", " and ")
                    if value.endswith(" and "):
                        value = value[:-5]
                elif mapped_key == "keywords":
                    value = value.replace(";", ", ")

                current_entry[mapped_key] = value

    if current_entry:
        entries.append(current_entry)
        
    # Post-process entries
    for entry in entries:
        entry['ENTRYTYPE'] = 'article'
        entry['ID'] = generate_unique_id(entry)
        # Ensure year exists
        if 'year' not in entry and 'date' in entry:
             m = re.search(r'\d{4}', entry['date'])
             if m:
                 entry['year'] = m.group(0)

    return entries

def parse_pubmed_nbib(content: Optional[str]) -> List[Dict[str, Any]]:
    """
    Parse PubMed .nbib (MEDLINE) format using dispatch dictionary pattern.
    """
    if not content or not content.strip():
        return []

    # Helper functions for field processing
    def _accumulate_author(entry: Dict[str, Any], value: str) -> None:
        """Accumulate author names."""
        if 'author' in entry:
            entry['author'] += " and " + value
        else:
            entry['author'] = value

    def _accumulate_keywords(entry: Dict[str, Any], value: str) -> None:
        """Accumulate keywords."""
        if 'keywords' in entry:
            entry['keywords'] += ", " + value
        else:
            entry['keywords'] = value

    def _accumulate_mesh(entry: Dict[str, Any], value: str) -> None:
        """Accumulate MeSH terms as keywords."""
        clean_mesh = value.replace("*", "")
        _accumulate_keywords(entry, clean_mesh)

    def _extract_year(entry: Dict[str, Any], value: str) -> None:
        """Extract year from date string."""
        m = re.search(r'\d{4}', value)
        if m:
            entry['year'] = m.group(0)

    def _extract_doi(entry: Dict[str, Any], value: str) -> None:
        """Extract DOI from LID field."""
        if "[doi]" in value:
            entry['doi'] = value.replace("[doi]", "").strip()

    def _set_affiliation(entry: Dict[str, Any], value: str) -> None:
        """Set affiliation only if not already set."""
        if 'affiliation' not in entry:
            entry['affiliation'] = value

    # Dispatch dictionary: MEDLINE field key -> (target field name, processor function)
    # Processor function takes (entry, value) and modifies entry in place
    MEDLINE_FIELD_MAP = {
        # Simple field mappings (no processor needed)
        "TI": ("title", None),
        "AB": ("abstract", None),
        "JT": ("journal", None),
        "VI": ("volume", None),
        "IP": ("number", None),
        "PG": ("pages", None),
        "IS": ("issn", None),
        "PT": ("type", None),
        "PMID": ("pmid", None),
        "PMC": ("pmc", None),
        "PB": ("publisher", None),
        "PL": ("publication_location", None),
        "TA": ("journal_abbrev", None),
        "LA": ("language", None),
        "JID": ("journal_id", None),
        "ISBN": ("isbn", None),
        "BTI": ("book_title", None),
        "CI": ("copyright", None),
        "COIS": ("conflict_of_interest", None),
        "CRDT": ("create_date", None),
        "DCOM": ("completion_date", None),
        "DEP": ("publication_date", None),
        "EDAT": ("entrez_date", None),
        "FED": ("first_editor", None),
        "LR": ("last_revision_date", None),
        "PHST": ("publication_history", None),
        "PMCR": ("pmc_cited", None),
        "PST": ("publication_status", None),
        "RF": ("references_count", None),
        "SB": ("subset", None),
        "SO": ("source", None),
        "STAT": ("status", None),

        # Complex mappings requiring processor functions
        "FAU": ("author", _accumulate_author),
        "OT": ("keywords", _accumulate_keywords),
        "MH": ("keywords", _accumulate_mesh),
        "DP": ("year", _extract_year),
        "LID": ("doi", _extract_doi),
        "AD": ("affiliation", _set_affiliation),
        "AID": ("other_ids", _accumulate_keywords),
        "AUID": ("author_ids", _accumulate_keywords),
        "ED": ("editor", _accumulate_author),
        "OTO": ("other_titles", _accumulate_keywords),
    }

    entries = []
    current_entry = {}

    lines = content.splitlines()
    last_field = None  # Track the internal field name for continuation

    try:
        for line in lines:
            if not line.strip():
                if current_entry:
                    entries.append(current_entry)
                    current_entry = {}
                    last_field = None
                continue

            # MEDLINE format: "KEY - Value" (Key is 4 chars max usually)
            # Continuation lines start with spaces
            if line.startswith("      "):  # Continuation
                if last_field and last_field in current_entry:
                    current_entry[last_field] += " " + line.strip()
            else:
                match = re.match(r"^([A-Z]{2,4})\s*-\s*(.*)$", line)
                if match:
                    key = match.group(1).strip()
                    value = match.group(2).strip()
                    last_field = None  # Reset last_field for new key

                    # Use dispatch dictionary
                    if key in MEDLINE_FIELD_MAP:
                        field_name, processor = MEDLINE_FIELD_MAP[key]

                        if processor:
                            # Use processor function
                            processor(current_entry, value)
                        else:
                            # Direct assignment
                            current_entry[field_name] = value

                        # Set last_field for continuation if it's a string field
                        if field_name and isinstance(current_entry.get(field_name), str):
                            last_field = field_name
    except Exception as e:
        logger.warning(f"Error parsing PubMed .nbib file: {e}", exc_info=True)
        # Return what we have parsed so far

    if current_entry:
        entries.append(current_entry)

    # Post-process entries
    for entry in entries:
        entry['ENTRYTYPE'] = 'article'
        if 'ID' not in entry:
            entry['ID'] = generate_unique_id(entry)

    return entries


def sanitize_latex(text: str) -> str:
    """
    Sanitize LaTeX commands from text to prevent injection attacks.

    Removes potentially dangerous LaTeX commands while preserving
    mathematical notation and common formatting.

    Args:
        text: Text that may contain LaTeX commands

    Returns:
        Sanitized text with dangerous commands removed
    """
    if not text:
        return text

    # Remove dangerous LaTeX commands
    # These commands could be exploited for malicious purposes
    dangerous_patterns = [
        r'\\write\d+',  # \write18 can execute system commands
        r'\\input\s*{',  # \input can include arbitrary files
        r'\\include\s*{',  # \include can include arbitrary files
        r'\\openout\s*\\',  # \openout for file operations
        r'\\closeout\s*\\',  # \closeout for file operations
        r'\\immediate\s*',  # \immediate for immediate execution
        r'\\shipout\s*',  # \shipout operations
    ]

    for pattern in dangerous_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)

    # Remove common LaTeX formatting braces (keep content)
    text = re.sub(r'\{|\}', '', text)

    return text


def parse_bibtex(content: str) -> List[Dict[str, Any]]:
    """
    Parse BibTeX format with security hardening.

    Configures parser to reject unknown types and sanitizes
    title and abstract fields to prevent LaTeX injection.
    """
    # Configure BibTexParser with safe options
    parser = BibTexParser()
    parser.ignore_nonstandard_types = True  # Reject unknown types
    parser.common_strings = True
    parser.homogenize_fields = True  # Normalize fields
    parser.interpolate_strings = False  # Disable string interpolation
    parser.alt_dict = {}  # Disable custom field mappings

    try:
        bib_database = bibtexparser.loads(content, parser=parser)
    except Exception as e:
        logger.warning(f"Error parsing BibTeX: {e}")
        return []

    # Validate and sanitize entries
    entries = []
    for entry in bib_database.entries:
        # Validate required fields
        if not all(k in entry for k in ['ID', 'ENTRYTYPE']):
            logger.warning(f"Skipping invalid entry (missing ID or ENTRYTYPE): {entry.get('ID', 'unknown')}")
            continue

        # Sanitize title and abstract for LaTeX commands
        for field in ['title', 'abstract']:
            if field in entry and isinstance(entry[field], str):
                entry[field] = sanitize_latex(entry[field])

        entries.append(entry)

    return entries

