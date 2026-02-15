"""
Unified configuration management for lit_metrics.

Supports TOML (primary) and YAML (legacy) formats with hierarchical configuration
(global → project → user) and type-safe dataclasses.
"""

import os
import platform
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union

import toml
import yaml


# ============================================================================
# Configuration Dataclasses
# ============================================================================

@dataclass
class ProjectConfig:
    """Project metadata configuration."""
    name: str = "Untitled Project"
    description: str = ""
    created: str = ""
    version: str = "0.1.0"


@dataclass
class LLMProviderConfig:
    """LLM provider configuration."""
    name: str = "default"
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-3.5-turbo"


@dataclass
class LLMConfig:
    """LLM configuration."""
    providers: List[Dict[str, str]] = field(default_factory=list)
    enable_cache: bool = True
    cache_dir: Optional[str] = None
    cache_expire_days: int = 7

    def get_providers(self) -> List[LLMProviderConfig]:
        """Convert list of dicts to LLMProviderConfig objects."""
        return [LLMProviderConfig(**p) if isinstance(p, dict) else p for p in self.providers]


@dataclass
class DedupConfig:
    """Deduplication configuration."""
    fuzzy_threshold: int = 95
    strategy: str = "database_priority"  # or "conservative", "aggressive"
    field_priority: List[str] = field(default_factory=lambda: ["wos", "scopus", "pubmed", "cnki"])
    enable_abstract_supplement: bool = True


@dataclass
class ScreeningConfig:
    """Screening configuration."""
    topic: str = ""
    objective: str = ""
    criterion: List[str] = field(default_factory=list)
    mode: str = "single"  # 'single' or 'multi'
    providers: List[Union[str, Dict[str, str]]] = field(default_factory=list)
    batch_size: int = 10
    max_tokens: int = 4096
    custom_prompt: Optional[str] = None
    enable_cache: bool = True
    language: str = "Chinese"


@dataclass
class DataConfig:
    """Data paths configuration."""
    input_bib: Optional[str] = None
    output_dir: str = "outputs"
    thesaurus: Optional[str] = None


@dataclass
class VisualizationConfig:
    """Visualization configuration."""
    figure_dpi: int = 300
    figure_format: str = 'png'
    default_figsize: Tuple[int, int] = (12, 8)
    vector_format: str = 'svg'
    enable_vector_output: bool = True
    label_fontsize: int = 12
    title_fontsize: int = 16
    colormap: str = 'viridis'
    font_family_priority: List[str] = field(default_factory=list)


@dataclass
class NetworkConfig:
    """Network analysis configuration."""
    max_nodes: int = 50
    collaboration_threshold: int = 2
    cooccurrence_threshold: int = 2
    layout_k: float = 0.5
    node_size_range: Tuple[int, int] = (200, 1000)
    layout_seed: int = 42
    edge_alpha: float = 0.4
    min_node_distance: float = 0.0


@dataclass
class AnalysisConfig:
    """Analysis parameters configuration."""
    top_n_authors: int = 10
    top_n_journals: int = 10
    top_n_keywords: int = 20
    top_n_institutions: int = 15
    top_n_countries: int = 15


@dataclass
class OutputControlConfig:
    """Output control configuration."""
    plot_trend: bool = True
    plot_growth: bool = True
    plot_author_bar: bool = True
    plot_author_network: bool = True
    plot_journal_bar: bool = True
    plot_keyword_bar: bool = True
    plot_keyword_cloud: bool = True
    plot_keyword_network: bool = True
    plot_citation_dist: bool = True


# ============================================================================
# Font Manager (from existing code)
# ============================================================================

class FontManager:
    """Cross-platform font manager."""

    FONT_PATHS: Dict[str, List[str]] = {
        'Windows': [
            'C:/Windows/Fonts/simhei.ttf',
            'C:/Windows/Fonts/msyh.ttc',
            'C:/Windows/Fonts/simsun.ttc',
        ],
        'Linux': [
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        ],
        'Darwin': [  # macOS
            '/System/Library/Fonts/PingFang.ttc',
            '/System/Library/Fonts/STHeiti Light.ttc',
        ]
    }

    def __init__(self, priority_list: List[str] = None):
        self.system = platform.system()
        self._font_path: Optional[str] = None
        self.priority_list = priority_list or []

    def get_available_font_path(self) -> Optional[str]:
        """Get available font file path."""
        if self._font_path is None:
            paths = self.FONT_PATHS.get(self.system, self.FONT_PATHS['Linux'])
            for path in paths:
                if os.path.exists(path):
                    self._font_path = path
                    break
        return self._font_path

    def configure_matplotlib(self):
        """Configure matplotlib font settings."""
        import matplotlib.pyplot as plt

        font_list = self.priority_list.copy()

        if self.system == 'Windows':
            font_list.extend(['Microsoft YaHei', 'SimHei'])
        elif self.system == 'Darwin':
            font_list.extend(['PingFang SC', 'Heiti SC'])
        else:
            font_list.extend(['WenQuanYi Zen Hei', 'DejaVu Sans'])

        plt.rcParams['font.sans-serif'] = font_list
        plt.rcParams['axes.unicode_minus'] = False


# ============================================================================
# Unified Configuration Manager
# ============================================================================

class ConfigurationManager:
    """
    Unified configuration manager with hierarchical configuration support.

    Features:
    - TOML (primary) and YAML (legacy) support
    - Hierarchical configuration: global → project → user
    - Type-safe dataclasses
    - Auto-discovery of config files
    - Backward compatibility with existing YAML configs
    """

    DEFAULT_CONFIG_FILENAME = ".lit_metrics.toml"
    LEGACY_CONFIG_FILENAME = "analysis_config.yaml"

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.

        Args:
            config_path: Path to configuration file (TOML or YAML).
                        If None, auto-discovers config file.
        """
        self.config_path = config_path
        self.config_dir: Optional[Path] = None

        # Initialize all configuration sections with defaults
        self.project = ProjectConfig()
        self.llm = LLMConfig()
        self.dedup = DedupConfig()
        self.screening = ScreeningConfig()
        self.data = DataConfig()
        self.visualization = VisualizationConfig()
        self.network = NetworkConfig()
        self.analysis = AnalysisConfig()
        self.output_control = OutputControlConfig()

        # Font manager
        self.font_manager = FontManager(self.visualization.font_family_priority)

        # Load configuration if path provided or discovered
        if config_path:
            self.load(config_path)
        else:
            self.auto_discover_and_load()

    def auto_discover_and_load(self) -> bool:
        """
        Auto-discover and load configuration file.

        Search order:
        1. Current directory: .lit_metrics.toml
        2. Parent directories (up to project root)
        3. Legacy YAML: analysis_config.yaml

        Returns:
            True if config file found and loaded, False otherwise
        """
        # Search for TOML config
        current_dir = Path.cwd()

        for parent in [current_dir, *current_dir.parents]:
            toml_path = parent / self.DEFAULT_CONFIG_FILENAME
            if toml_path.exists():
                return self.load(str(toml_path))

        # Fallback to legacy YAML
        yaml_path = current_dir / self.LEGACY_CONFIG_FILENAME
        if yaml_path.exists():
            return self.load(str(yaml_path))

        return False

    def load(self, config_path: str) -> bool:
        """
        Load configuration from file (TOML or YAML).

        Args:
            config_path: Path to configuration file

        Returns:
            True if loaded successfully, False otherwise
        """
        path = Path(config_path)

        if not path.exists():
            print(f"[Config] Warning: Config file not found: {config_path}")
            return False

        self.config_path = str(path)
        self.config_dir = path.parent

        try:
            # Detect format by extension
            if path.suffix in ['.toml']:
                return self._load_toml(path)
            elif path.suffix in ['.yaml', '.yml']:
                return self._load_yaml(path)
            else:
                print(f"[Config] Warning: Unsupported config format: {path.suffix}")
                return False

        except Exception as e:
            print(f"[Config] Error loading config: {e}")
            return False

    def _load_toml(self, path: Path) -> bool:
        """Load TOML configuration file."""
        with open(path, 'r', encoding='utf-8') as f:
            data = toml.load(f)

        print(f"[Config] Loaded TOML configuration from {path}")

        # Parse each section
        if 'project' in data:
            self._update_dataclass(self.project, data['project'])

        if 'llm' in data:
            self._update_dataclass(self.llm, data['llm'])

        if 'dedup' in data:
            self._update_dataclass(self.dedup, data['dedup'])

        if 'screening' in data:
            self._update_dataclass(self.screening, data['screening'])

        if 'data' in data:
            self._update_dataclass(self.data, data['data'])

        if 'visualization' in data:
            self._update_dataclass(self.visualization, data['visualization'])

        if 'network' in data:
            self._update_dataclass(self.network, data['network'])

        if 'analysis' in data:
            self._update_dataclass(self.analysis, data['analysis'])

        if 'output_control' in data:
            self._update_dataclass(self.output_control, data['output_control'])

        return True

    def _load_yaml(self, path: Path) -> bool:
        """Load YAML configuration file (legacy support)."""
        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        print(f"[Config] Loaded YAML configuration from {path} (legacy mode)")

        # Parse each section (mapping from legacy names)
        if 'data' in data:
            self._update_dataclass(self.data, data['data'])

        if 'visualization' in data:
            self._update_dataclass(self.visualization, data['visualization'])

        if 'network' in data:
            self._update_dataclass(self.network, data['network'])

        if 'analysis' in data:
            self._update_dataclass(self.analysis, data['analysis'])

        if 'output_control' in data:
            self._update_dataclass(self.output_control, data['output_control'])

        return True

    def _update_dataclass(self, obj: Any, data: Dict[str, Any]):
        """Update dataclass fields from dictionary."""
        for key, value in data.items():
            if hasattr(obj, key):
                setattr(obj, key, value)

    def save(self, output_path: Optional[str] = None, format: str = 'toml') -> bool:
        """
        Save configuration to file.

        Args:
            output_path: Output file path (default: original config path)
            format: Output format ('toml' or 'yaml')

        Returns:
            True if saved successfully, False otherwise
        """
        if output_path is None:
            output_path = self.config_path

        if output_path is None:
            output_path = self.DEFAULT_CONFIG_FILENAME

        path = Path(output_path)

        try:
            # Build config dictionary
            config_dict = {
                'project': self._dataclass_to_dict(self.project),
                'llm': self._dataclass_to_dict(self.llm),
                'dedup': self._dataclass_to_dict(self.dedup),
                'screening': self._dataclass_to_dict(self.screening),
                'data': self._dataclass_to_dict(self.data),
                'visualization': self._dataclass_to_dict(self.visualization),
                'network': self._dataclass_to_dict(self.network),
                'analysis': self._dataclass_to_dict(self.analysis),
                'output_control': self._dataclass_to_dict(self.output_control),
            }

            # Save in requested format
            if format == 'toml':
                with open(path, 'w', encoding='utf-8') as f:
                    toml.dump(config_dict, f)
            elif format == 'yaml':
                with open(path, 'w', encoding='utf-8') as f:
                    yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True)
            else:
                raise ValueError(f"Unsupported format: {format}")

            print(f"[Config] Saved configuration to {path}")
            return True

        except Exception as e:
            print(f"[Config] Error saving config: {e}")
            return False

    def _dataclass_to_dict(self, obj: Any) -> Dict[str, Any]:
        """Convert dataclass to dictionary."""
        if hasattr(obj, '__dataclass_fields__'):
            return {
                k: self._dataclass_to_dict(v) if hasattr(v, '__dataclass_fields__') else v
                for k, v in obj.__dict__.items()
            }
        return obj

    def get(self, section: str, key: str, default: Any = None) -> Any:
        """
        Get configuration value by section and key.

        Args:
            section: Configuration section name (e.g., 'llm', 'dedup')
            key: Configuration key
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        section_obj = getattr(self, section, None)
        if section_obj and hasattr(section_obj, key):
            return getattr(section_obj, key)
        return default

    def set(self, section: str, key: str, value: Any) -> bool:
        """
        Set configuration value by section and key.

        Args:
            section: Configuration section name
            key: Configuration key
            value: Value to set

        Returns:
            True if set successfully, False otherwise
        """
        section_obj = getattr(self, section, None)
        if section_obj and hasattr(section_obj, key):
            setattr(section_obj, key, value)
            return True
        return False


# ============================================================================
# Convenience Functions
# ============================================================================

_config_instance: Optional[ConfigurationManager] = None


def get_config() -> ConfigurationManager:
    """Get global configuration instance (singleton)."""
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigurationManager()
    return _config_instance


def configure(config_path: str) -> ConfigurationManager:
    """
    Configure global settings.

    Args:
        config_path: Path to configuration file

    Returns:
        ConfigurationManager instance
    """
    global _config_instance
    _config_instance = ConfigurationManager(config_path)
    return _config_instance
