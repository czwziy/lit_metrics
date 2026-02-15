"""
Unified logging system for lit_metrics.

Provides standardized logging configuration with:
- Multi-level logging
- File rotation
- Multiple output targets (console, file)
"""

import os
import sys
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output."""

    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
    }
    RESET = '\033[0m'

    def format(self, record):
        # Save original level name
        orig_levelname = record.levelname

        # Add colors
        if record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"

        result = super().format(record)

        # Restore original level name
        record.levelname = orig_levelname

        return result


def setup_logger(
    name: str = "lit_metrics",
    level: int = logging.INFO,
    log_dir: Optional[str] = None,
    log_file: str = "lit_metrics.log",
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
    console_output: bool = True,
    file_output: bool = True
) -> logging.Logger:
    """
    Configure and return a logger.

    Args:
        name: Logger name
        level: Logging level
        log_dir: Log directory (default: project_root/logs)
        log_file: Log file name
        max_bytes: Maximum size of single log file
        backup_count: Number of backup files to keep
        console_output: Whether to output to console
        file_output: Whether to output to file

    Returns:
        Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Log formats
    console_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    file_format = '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'

    # Console handler
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # Windows doesn't support ANSI colors well
        if os.name == 'nt':
            console_formatter = logging.Formatter(console_format, datefmt='%H:%M:%S')
        else:
            console_formatter = ColoredFormatter(console_format, datefmt='%H:%M:%S')

        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

    # File handler
    if file_output:
        if log_dir is None:
            # Default log directory: try to find project root
            # Navigate up from src/lit_metrics/core
            current_file_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.abspath(os.path.join(current_file_dir, "..", "..", ".."))
            log_dir = os.path.join(project_root, "logs")

        os.makedirs(log_dir, exist_ok=True)
        log_path = os.path.join(log_dir, log_file)

        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_formatter = logging.Formatter(file_format)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger


# Global logger instance
_default_logger: Optional[logging.Logger] = None


def get_logger(name: str = "lit_metrics") -> logging.Logger:
    """
    Get logger (lazy loading).

    If not yet configured, initializes with default settings.
    """
    global _default_logger

    if _default_logger is None:
        _default_logger = setup_logger(name)

    return _default_logger


def configure_logging(
    level: str = "INFO",
    log_dir: Optional[str] = None,
    **kwargs
):
    """
    Configure global logging.

    Args:
        level: Logging level string (DEBUG/INFO/WARNING/ERROR/CRITICAL)
        log_dir: Log directory
        **kwargs: Other configuration parameters
    """
    global _default_logger

    level_map = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }

    log_level = level_map.get(level.upper(), logging.INFO)

    # Remove existing handlers
    if _default_logger:
        for handler in _default_logger.handlers[:]:
            _default_logger.removeHandler(handler)

    _default_logger = setup_logger(
        level=log_level,
        log_dir=log_dir,
        **kwargs
    )


class LoggerMixin:
    """
    Logging mixin class.

    Provides convenient logging functionality for classes.

    Example:
        class MyClass(LoggerMixin):
            def do_something(self):
                self.logger.info("Doing something...")
                try:
                    result = self.risky_operation()
                except Exception as e:
                    self.logger.error(f"Operation failed: {e}", exc_info=True)
    """

    def __init__(self):
        self._logger: Optional[logging.Logger] = None

    @property
    def logger(self) -> logging.Logger:
        """Get logger instance."""
        if self._logger is None:
            self._logger = get_logger(self.__class__.__name__)
        return self._logger


# Convenience functions
def debug(msg: str, *args, **kwargs):
    """Log DEBUG level message."""
    get_logger().debug(msg, *args, **kwargs)


def info(msg: str, *args, **kwargs):
    """Log INFO level message."""
    get_logger().info(msg, *args, **kwargs)


def warning(msg: str, *args, **kwargs):
    """Log WARNING level message."""
    get_logger().warning(msg, *args, **kwargs)


def error(msg: str, *args, **kwargs):
    """Log ERROR level message."""
    get_logger().error(msg, *args, **kwargs)


def critical(msg: str, *args, **kwargs):
    """Log CRITICAL level message."""
    get_logger().critical(msg, *args, **kwargs)
