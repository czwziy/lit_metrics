"""
AI-assisted literature screening module.

Provides LLM-based screening of bibliographic records with:
- Multiple provider support
- Batch processing
- Progress tracking
- Result caching
"""

from lit_metrics.screening.engine import ScreeningEngine, screen_papers

__all__ = [
    "ScreeningEngine",
    "screen_papers",
]
