"""
Bibliographic deduplication module.

Provides deduplication of bibliographic records from multiple sources
(CNKI, PubMed, WoS, Scopus, etc.) using fuzzy matching and field merging.
"""

from lit_metrics.dedup.engine import DeduplicatorEngine, deduplicate_files

__all__ = [
    "DeduplicatorEngine",
    "deduplicate_files",
]
