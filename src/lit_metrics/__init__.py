"""
lit_metrics - A professional bibliometric analysis toolkit with AI-assisted screening.

This package provides tools for:
- Bibliographic deduplication (multiple formats, fuzzy matching)
- AI-assisted literature screening (LLM-based)
- Comprehensive bibliometric analysis (networks, trends, citations)
- Interactive desktop UI (Streamlit)

Example:
    >>> from lit_metrics import Project, DeduplicatorEngine
    >>> project = Project.create("my_research")
    >>> engine = DeduplicatorEngine(project.config)
    >>> result = engine.deduplicate(data)
"""

__version__ = "0.1.0"
__author__ = "lit_metrics contributors"

from lit_metrics.core.project import Project

__all__ = [
    "Project",
    "__version__",
]
