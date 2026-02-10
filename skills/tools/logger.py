"""
统一日志系统

提供标准化的日志配置，支持分级日志、文件轮转、多输出目标。
"""

import os
import sys
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


class ColoredFormatter(logging.Formatter):
    """带颜色的日志格式化器（用于控制台输出）"""
    
    # ANSI颜色代码
    COLORS = {
        'DEBUG': '\033[36m',     # 青色
        'INFO': '\033[32m',      # 绿色
        'WARNING': '\033[33m',   # 黄色
        'ERROR': '\033[31m',     # 红色
        'CRITICAL': '\033[35m',  # 紫色
    }
    RESET = '\033[0m'
    
    def format(self, record):
        # 保存原始级别名称
        orig_levelname = record.levelname
        
        # 添加颜色
        if record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"
        
        result = super().format(record)
        
        # 恢复原始级别名称
        record.levelname = orig_levelname
        
        return result


def setup_logger(
    name: str = "sci_skills",
    level: int = logging.INFO,
    log_dir: Optional[str] = None,
    log_file: str = "sci_skills.log",
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
    console_output: bool = True,
    file_output: bool = True
) -> logging.Logger:
    """
    配置并返回日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别
        log_dir: 日志目录，默认使用项目目录下的logs
        log_file: 日志文件名
        max_bytes: 单个日志文件最大大小
        backup_count: 保留的备份文件数量
        console_output: 是否输出到控制台
        file_output: 是否输出到文件
    
    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    # 日志格式
    console_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    file_format = '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
    
    # 控制台处理器
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        
        # Windows不支持ANSI颜色，使用普通格式
        if os.name == 'nt':
            console_formatter = logging.Formatter(console_format, datefmt='%H:%M:%S')
        else:
            console_formatter = ColoredFormatter(console_format, datefmt='%H:%M:%S')
        
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
    
    # 文件处理器
    if file_output:
        if log_dir is None:
            # 默认日志目录: 尝试找到项目根目录 (假设 tools 在 .agent/skills/tools)
            # 向上回溯 3 级: .agent/skills/tools -> .agent/skills -> .agent -> project_root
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


# 全局日志记录器实例
_default_logger: Optional[logging.Logger] = None


def get_logger(name: str = "sci_skills") -> logging.Logger:
    """
    获取日志记录器（懒加载）
    
    如果尚未配置，使用默认配置初始化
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
    配置全局日志
    
    Args:
        level: 日志级别字符串 (DEBUG/INFO/WARNING/ERROR/CRITICAL)
        log_dir: 日志目录
        **kwargs: 其他配置参数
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
    
    # 移除现有处理器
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
    日志混入类
    
    为类提供便捷的日志记录功能
    
    使用示例：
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
        """获取日志记录器"""
        if self._logger is None:
            self._logger = get_logger(self.__class__.__name__)
        return self._logger


# 便捷函数
def debug(msg: str, *args, **kwargs):
    """记录DEBUG级别日志"""
    get_logger().debug(msg, *args, **kwargs)


def info(msg: str, *args, **kwargs):
    """记录INFO级别日志"""
    get_logger().info(msg, *args, **kwargs)


def warning(msg: str, *args, **kwargs):
    """记录WARNING级别日志"""
    get_logger().warning(msg, *args, **kwargs)


def error(msg: str, *args, **kwargs):
    """记录ERROR级别日志"""
    get_logger().error(msg, *args, **kwargs)


def critical(msg: str, *args, **kwargs):
    """记录CRITICAL级别日志"""
    get_logger().critical(msg, *args, **kwargs)


if __name__ == "__main__":
    # 测试代码
    logger = setup_logger("test")
    
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    logger.critical("This is a critical message")
    
    # 测试混入类
    class TestClass(LoggerMixin):
        def test_method(self):
            self.logger.info("Testing LoggerMixin")
    
    test = TestClass()
    test.test_method()
