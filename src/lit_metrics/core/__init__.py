"""
Core functionality for lit_metrics.

This module contains shared utilities and foundational classes:
- Configuration management (TOML/YAML)
- Project management
- LLM integration (manager, cache)
- Logging utilities
- Bibliographic utilities
- Exception hierarchy
"""

from lit_metrics.core.config import ConfigurationManager, get_config, configure
from lit_metrics.core.global_config import GlobalConfig, get_global_config
from lit_metrics.core.project import Project
from lit_metrics.core.logging import setup_logger, get_logger, LoggerMixin
from lit_metrics.core.exceptions import (
    LitMetricsError,
    DataLoadingError,
    DataValidationError,
    AnalysisError,
    VisualizationError,
    NetworkAnalysisError,
    ConfigurationError,
)

__all__ = [
    "ConfigurationManager",
    "GlobalConfig",
    "Project",
    "get_config",
    "get_global_config",
    "configure",
    "setup_logger",
    "get_logger",
    "LoggerMixin",
    "LitMetricsError",
    "DataLoadingError",
    "DataValidationError",
    "AnalysisError",
    "VisualizationError",
    "NetworkAnalysisError",
    "ConfigurationError",
]
