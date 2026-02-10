"""
文献计量学分析自定义异常模块

提供结构化的异常处理机制，便于错误诊断和调试。
"""

from typing import Optional, Any


class BibliometricError(Exception):
    """文献计量学分析基础异常类"""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        if self.details:
            details_str = ", ".join(f"{k}={v}" for k, v in self.details.items())
            return f"{self.message} ({details_str})"
        return self.message


class DataLoadingError(BibliometricError):
    """数据加载异常"""
    
    def __init__(self, message: str, file_path: Optional[str] = None, 
                 encoding: Optional[str] = None):
        details = {}
        if file_path:
            details['file'] = file_path
        if encoding:
            details['encoding'] = encoding
        super().__init__(f"数据加载失败: {message}", details)


class DataValidationError(BibliometricError):
    """数据验证异常"""
    
    def __init__(self, message: str, field: Optional[str] = None, 
                 value: Any = None):
        details = {}
        if field:
            details['field'] = field
        if value is not None:
            details['value'] = str(value)[:50]  # 限制长度
        super().__init__(f"数据验证失败: {message}", details)


class AnalysisError(BibliometricError):
    """分析过程异常"""
    
    def __init__(self, message: str, analysis_type: Optional[str] = None):
        details = {}
        if analysis_type:
            details['analysis'] = analysis_type
        super().__init__(f"分析失败: {message}", details)


class VisualizationError(BibliometricError):
    """可视化异常"""
    
    def __init__(self, message: str, chart_type: Optional[str] = None,
                 output_path: Optional[str] = None):
        details = {}
        if chart_type:
            details['chart'] = chart_type
        if output_path:
            details['output'] = output_path
        super().__init__(f"可视化失败: {message}", details)


class NetworkAnalysisError(AnalysisError):
    """网络分析异常"""
    
    def __init__(self, message: str, network_type: Optional[str] = None,
                 node_count: Optional[int] = None):
        details = {}
        if network_type:
            details['network_type'] = network_type
        if node_count is not None:
            details['nodes'] = node_count
        super().__init__(message, 'network')
        self.details.update(details)


class ConfigurationError(BibliometricError):
    """配置异常"""
    
    def __init__(self, message: str, config_key: Optional[str] = None):
        details = {}
        if config_key:
            details['config_key'] = config_key
        super().__init__(f"配置错误: {message}", details)


class FontNotFoundError(ConfigurationError):
    """字体未找到异常"""
    
    def __init__(self, system: Optional[str] = None):
        message = "未找到可用的中文字体"
        details = {}
        if system:
            details['system'] = system
        super().__init__(message, 'font')
        self.details.update(details)


def safe_int_conversion(value: Any, field_name: str = "value", 
                        default: int = 0) -> int:
    """
    安全地将值转换为整数
    
    Args:
        value: 待转换的值
        field_name: 字段名称（用于错误报告）
        default: 转换失败时的默认值
    
    Returns:
        转换后的整数值
    
    Raises:
        DataValidationError: 当转换失败且未提供默认值时
    """
    if value is None or value == '':
        return default
    
    try:
        return int(value)
    except (ValueError, TypeError) as e:
        raise DataValidationError(
            f"无法将值转换为整数: {str(e)}",
            field=field_name,
            value=value
        )


def validate_dataframe(df: Any, required_columns: list,
                       context: str = "analysis") -> None:
    """
    验证 DataFrame 是否包含必需的列
    
    Args:
        df: 待验证的 DataFrame
        required_columns: 必需的列名列表
        context: 验证上下文（用于错误报告）
    
    Raises:
        DataValidationError: 当验证失败时
    """
    import pandas as pd
    
    if not isinstance(df, pd.DataFrame):
        raise DataValidationError(
            f"输入数据必须是 pandas DataFrame，实际类型: {type(df).__name__}",
            field="input_data"
        )
    
    if df.empty:
        raise DataValidationError(
            "输入数据为空 DataFrame",
            field="input_data"
        )
    
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise DataValidationError(
            f"缺少必需的列: {', '.join(missing_columns)}",
            field="columns",
            value=f"可用列: {', '.join(df.columns)}"
        )


def validate_file_path(file_path: str, must_exist: bool = True,
                       extensions: Optional[list] = None) -> None:
    """
    验证文件路径
    
    Args:
        file_path: 文件路径
        must_exist: 是否要求文件必须存在
        extensions: 允许的文件扩展名列表
    
    Raises:
        DataValidationError: 当验证失败时
    """
    import os
    
    if not file_path:
        raise DataValidationError("文件路径不能为空", field="file_path")
    
    if must_exist and not os.path.exists(file_path):
        raise DataValidationError(
            f"文件不存在: {file_path}",
            field="file_path",
            value=file_path
        )
    
    if extensions:
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in [e.lower() for e in extensions]:
            raise DataValidationError(
                f"不支持的文件格式: {ext}，支持的格式: {', '.join(extensions)}",
                field="file_path",
                value=file_path
            )
