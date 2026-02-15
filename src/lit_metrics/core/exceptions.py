"""
Custom exceptions for lit_metrics.

Provides structured exception handling for error diagnosis and debugging.
"""

from typing import Optional, Any


class LitMetricsError(Exception):
    """Base exception class for lit_metrics."""

    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self) -> str:
        if self.details:
            details_str = ", ".join(f"{k}={v}" for k, v in self.details.items())
            return f"{self.message} ({details_str})"
        return self.message


class DataLoadingError(LitMetricsError):
    """Exception raised when data loading fails."""

    def __init__(self, message: str, file_path: Optional[str] = None,
                 encoding: Optional[str] = None):
        details = {}
        if file_path:
            details['file'] = file_path
        if encoding:
            details['encoding'] = encoding
        super().__init__(f"Data loading failed: {message}", details)


class DataValidationError(LitMetricsError):
    """Exception raised when data validation fails."""

    def __init__(self, message: str, field: Optional[str] = None,
                 value: Any = None):
        details = {}
        if field:
            details['field'] = field
        if value is not None:
            details['value'] = str(value)[:50]  # Limit length
        super().__init__(f"Data validation failed: {message}", details)


class AnalysisError(LitMetricsError):
    """Exception raised during analysis process."""

    def __init__(self, message: str, analysis_type: Optional[str] = None):
        details = {}
        if analysis_type:
            details['analysis'] = analysis_type
        super().__init__(f"Analysis failed: {message}", details)


class VisualizationError(LitMetricsError):
    """Exception raised during visualization."""

    def __init__(self, message: str, chart_type: Optional[str] = None,
                 output_path: Optional[str] = None):
        details = {}
        if chart_type:
            details['chart'] = chart_type
        if output_path:
            details['output'] = output_path
        super().__init__(f"Visualization failed: {message}", details)


class NetworkAnalysisError(AnalysisError):
    """Exception raised during network analysis."""

    def __init__(self, message: str, network_type: Optional[str] = None,
                 node_count: Optional[int] = None):
        details = {}
        if network_type:
            details['network_type'] = network_type
        if node_count is not None:
            details['nodes'] = node_count
        super().__init__(message, 'network')
        self.details.update(details)


class ConfigurationError(LitMetricsError):
    """Exception raised for configuration errors."""

    def __init__(self, message: str, config_key: Optional[str] = None):
        details = {}
        if config_key:
            details['config_key'] = config_key
        super().__init__(f"Configuration error: {message}", details)


class FontNotFoundError(ConfigurationError):
    """Exception raised when required fonts are not found."""

    def __init__(self, system: Optional[str] = None):
        message = "No available Chinese font found"
        details = {}
        if system:
            details['system'] = system
        super().__init__(message, 'font')
        self.details.update(details)


def safe_int_conversion(value: Any, field_name: str = "value",
                        default: int = 0) -> int:
    """
    Safely convert a value to integer.

    Args:
        value: Value to convert
        field_name: Field name (for error reporting)
        default: Default value if conversion fails

    Returns:
        Converted integer value

    Raises:
        DataValidationError: When conversion fails and no default is provided
    """
    if value is None or value == '':
        return default

    try:
        return int(value)
    except (ValueError, TypeError) as e:
        raise DataValidationError(
            f"Cannot convert value to integer: {str(e)}",
            field=field_name,
            value=value
        )


def validate_dataframe(df: Any, required_columns: list,
                       context: str = "analysis") -> None:
    """
    Validate DataFrame contains required columns.

    Args:
        df: DataFrame to validate
        required_columns: List of required column names
        context: Validation context (for error reporting)

    Raises:
        DataValidationError: When validation fails
    """
    import pandas as pd

    if not isinstance(df, pd.DataFrame):
        raise DataValidationError(
            f"Input must be a pandas DataFrame, got: {type(df).__name__}",
            field="input_data"
        )

    if df.empty:
        raise DataValidationError(
            "Input data is an empty DataFrame",
            field="input_data"
        )

    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise DataValidationError(
            f"Missing required columns: {', '.join(missing_columns)}",
            field="columns",
            value=f"Available columns: {', '.join(df.columns)}"
        )


def validate_file_path(file_path: str, must_exist: bool = True,
                       extensions: Optional[list] = None) -> None:
    """
    Validate file path.

    Args:
        file_path: File path to validate
        must_exist: Whether file must exist
        extensions: List of allowed file extensions

    Raises:
        DataValidationError: When validation fails
    """
    import os

    if not file_path:
        raise DataValidationError("File path cannot be empty", field="file_path")

    if must_exist and not os.path.exists(file_path):
        raise DataValidationError(
            f"File does not exist: {file_path}",
            field="file_path",
            value=file_path
        )

    if extensions:
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in [e.lower() for e in extensions]:
            raise DataValidationError(
                f"Unsupported file format: {ext}, supported: {', '.join(extensions)}",
                field="file_path",
                value=file_path
            )
