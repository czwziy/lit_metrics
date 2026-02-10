"""
文献计量学分析配置模块

提供统一的配置管理，支持从 analysis_config.yaml 读取配置。
"""

import os
import sys
import platform
import yaml
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field



@dataclass
class DataConfig:
    """数据路径配置"""
    input_bib: Optional[str] = None
    output_dir: str = "refs/plots"
    thesaurus: Optional[str] = None

@dataclass
class VisualizationConfig:
    """可视化配置类"""
    figure_dpi: int = 300
    figure_format: str = 'png'
    default_figsize: Tuple[int, int] = (12, 8)
    vector_format: str = 'svg'
    enable_vector_output: bool = True
    vector_dpi: int = 300
    
    # 字体与布局
    label_fontsize: int = 12
    title_fontsize: int = 16
    bbox_inches: str = 'tight'
    
    # 颜色
    colormap: str = 'viridis'
    
    # 字体优先级
    font_family_priority: List[str] = field(default_factory=list)

@dataclass
class TrendAnalysisConfig:
    """趋势分析配置"""
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    plot_growth_rate: bool = True

@dataclass
class NetworkConfig:
    """网络分析配置类"""
    max_nodes: int = 50
    collaboration_threshold: int = 2
    cooccurrence_threshold: int = 2
    layout_k: float = 0.5
    node_size_range: Tuple[int, int] = (200, 1000)
    layout_seed: int = 42
    edge_alpha: float = 0.4
    min_node_size: int = 200
    component_spacing: float = 2.0
    min_node_distance: float = 0.0  # 节点最小距离 (0=禁用)

@dataclass
class AnalysisConfig:
    """分析参数配置类"""
    top_n_authors: int = 10
    top_n_journals: int = 10
    top_n_keywords: int = 20
    top_n_institutions: int = 15
    top_n_countries: int = 15
    top_n_cited_papers: int = 10

@dataclass
class KeywordAnalysisConfig:
    """关键词分析配置"""
    min_frequency: int = 5

@dataclass
class InstitutionAnalysisConfig:
    """机构分析配置"""
    blacklist: List[str] = field(default_factory=list)
    generic_terms: List[str] = field(default_factory=list)

@dataclass
class BurstDetectionConfig:
    """突现检测配置"""
    s_param: float = 2.0
    gamma_param: float = 1.0
    min_burst_length: int = 2

@dataclass
class ReportConfig:
    """报告配置"""
    title: str = "文献计量学分析报告"
    language: str = "zh"
    include_clustering: bool = True

@dataclass
class OutputControlConfig:
    """输出控制配置 - 控制是否生成特定图表"""
    # 趋势分析
    plot_trend: bool = True
    plot_growth: bool = True
    
    # 作者分析
    plot_author_bar: bool = True
    plot_author_network: bool = True
    plot_lotka: bool = True
    
    # 期刊分析
    plot_journal_bar: bool = True
    plot_journal_dist: bool = True
    
    # 关键词分析
    plot_keyword_bar: bool = True
    plot_keyword_cloud: bool = True
    plot_keyword_network: bool = True
    plot_keyword_burst: bool = True
    
    # 机构分析
    plot_institution_bar: bool = True
    plot_country_bar: bool = True
    
    # 引文分析
    plot_citation_dist: bool = True
    plot_citation_trend: bool = True



class FontManager:
    """跨平台字体管理器"""
    
    # 字体路径配置 (备用)
    FONT_PATHS: Dict[str, List[str]] = {
        'Windows': [
            'C:/Windows/Fonts/simhei.ttf',
            'C:/Windows/Fonts/msyh.ttc',
            'C:/Windows/Fonts/simsun.ttc',
            'C:/Windows/Fonts/Microsoft YaHei.ttf',
        ],
        'Linux': [
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        ],
        'Darwin': [  # macOS
            '/System/Library/Fonts/PingFang.ttc',
            '/System/Library/Fonts/STHeiti Light.ttc',
            '/System/Library/Fonts/Hiragino Sans GB.ttc',
            '/Library/Fonts/Arial Unicode.ttf',
        ]
    }
    
    def __init__(self, priority_list: List[str] = None):
        self.system = platform.system()
        self._font_path: Optional[str] = None
        self.priority_list = priority_list or []
    
    def get_available_font_path(self) -> Optional[str]:
        """获取可用的字体文件路径"""
        if self._font_path is None:
            paths = self.FONT_PATHS.get(self.system, self.FONT_PATHS['Linux'])
            for path in paths:
                if os.path.exists(path):
                    self._font_path = path
                    break
        return self._font_path
    
    def configure_matplotlib(self):
        """配置 matplotlib 字体设置"""
        import matplotlib.pyplot as plt
        
        # 1. 优先使用配置文件中的字体
        font_list = self.priority_list.copy()
        
        # 2. 添加系统默认备选
        if self.system == 'Windows':
            font_list.extend(['Microsoft YaHei', 'SimHei'])
        elif self.system == 'Darwin':
            font_list.extend(['PingFang SC', 'Heiti SC'])
        else:
            font_list.extend(['WenQuanYi Zen Hei', 'DejaVu Sans'])
            
        plt.rcParams['font.sans-serif'] = font_list
        plt.rcParams['axes.unicode_minus'] = False


class BibliometricConfig:
    """文献计量学分析主配置类"""
    
    def __init__(self):
        # 初始化默认值
        self.data = DataConfig()
        self.visualization = VisualizationConfig()
        self.network = NetworkConfig()
        self.analysis = AnalysisConfig()
        self.keyword = KeywordAnalysisConfig()
        self.institution = InstitutionAnalysisConfig()
        self.burst = BurstDetectionConfig()
        self.report = ReportConfig()
        self.output_control = OutputControlConfig()
        
        self.trend = TrendAnalysisConfig()
        self.font_manager = None
        
        # 尝试加载配置文件
        # self.load_from_yaml(DEFAULT_CONFIG_PATH) # Removed auto-load per user request

        
        # 初始化字体管理器
        self.font_manager = FontManager(self.visualization.font_family_priority)

    def load_from_yaml(self, path: str):
        """从YAML文件加载配置"""
        # 向上寻找项目根目录 (假设脚本在 .agent/skills/.../scripts)
        # 也可以尝试直接路径
        potential_paths = [
            path,
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", path), # e:\Codes\...\scripts -> root
            os.path.join(os.getcwd(), path)
        ]
        
        yaml_path = None
        for p in potential_paths:
            if os.path.exists(p):
                yaml_path = p
                break
        
        if not yaml_path:
            print(f"[Config] Warning: Configuration file '{path}' not found. Using defaults.")
            return

        try:
            with open(yaml_path, 'r', encoding='utf-8') as f:
                cfg_dict = yaml.safe_load(f)
                print(f"[Config] Loaded configuration from {yaml_path}")
                
                # --- Parsing ---
                if 'data' in cfg_dict:
                    d = cfg_dict['data']
                    self.data.input_bib = d.get('input_bib')
                    self.data.output_dir = d.get('output_dir', self.data.output_dir)
                    self.data.thesaurus = d.get('thesaurus')

                if 'visualization' in cfg_dict:
                    v = cfg_dict['visualization']
                    self.visualization.figure_dpi = v.get('figure_dpi', v.get('dpi', 300))
                    self.visualization.figure_format = v.get('figure_format', v.get('format', 'png'))
                    self.visualization.default_figsize = tuple(v.get('default_figsize', v.get('figsize', [12, 8])))
                    self.visualization.font_family_priority = v.get('font_family_priority', v.get('font_family', []))
                    self.visualization.colormap = v.get('colormap', 'viridis')
                    self.visualization.label_fontsize = v.get('label_fontsize', 12)
                    self.visualization.title_fontsize = v.get('title_fontsize', 16)
                    self.visualization.bbox_inches = v.get('bbox_inches', 'tight')

                # 支持 'trend' 或 'trend_analysis' 键名
                trend_cfg = cfg_dict.get('trend', cfg_dict.get('trend_analysis', {}))
                if trend_cfg:
                    self.trend.start_year = trend_cfg.get('start_year')
                    self.trend.end_year = trend_cfg.get('end_year')
                    self.trend.plot_growth_rate = trend_cfg.get('plot_growth_rate', True)
                
                # 支持 'analysis' 或 'top_n' 键名
                analysis_cfg = cfg_dict.get('analysis', cfg_dict.get('top_n', {}))
                if analysis_cfg:
                    self.analysis.top_n_authors = analysis_cfg.get('top_n_authors', analysis_cfg.get('authors', 10))
                    self.analysis.top_n_journals = analysis_cfg.get('top_n_journals', analysis_cfg.get('journals', 10))
                    self.analysis.top_n_keywords = analysis_cfg.get('top_n_keywords', analysis_cfg.get('keywords', 20))
                    self.analysis.top_n_institutions = analysis_cfg.get('top_n_institutions', analysis_cfg.get('institutions', 15))
                    self.analysis.top_n_countries = analysis_cfg.get('top_n_countries', analysis_cfg.get('countries', 15))
                    self.analysis.top_n_cited_papers = analysis_cfg.get('top_n_cited_papers', analysis_cfg.get('cited_papers', 10))

                if 'network' in cfg_dict:
                    n = cfg_dict['network']
                    self.network.max_nodes = n.get('max_nodes', 50)
                    self.network.collaboration_threshold = n.get('collaboration_threshold', 2)
                    self.network.cooccurrence_threshold = n.get('cooccurrence_threshold', 2)
                    self.network.layout_k = n.get('layout_k', 0.5)
                    self.network.node_size_range = tuple(n.get('node_size_range', [200, 1000]))
                    self.network.layout_seed = n.get('layout_seed', 42)
                    self.network.edge_alpha = n.get('edge_alpha', 0.4)
                    self.network.min_node_size = n.get('min_node_size', 200)
                    self.network.component_spacing = n.get('component_spacing', 2.0)
                    self.network.min_node_distance = n.get('min_node_distance', 0.0)

                # 支持 'keyword' 或 'keyword_analysis' 键名
                keyword_cfg = cfg_dict.get('keyword', cfg_dict.get('keyword_analysis', {}))
                if keyword_cfg:
                    self.keyword.min_frequency = keyword_cfg.get('min_frequency', 5)

                # 支持 'institution' 或 'institution_analysis' 键名
                institution_cfg = cfg_dict.get('institution', cfg_dict.get('institution_analysis', {}))
                if institution_cfg:
                    self.institution.blacklist = institution_cfg.get('blacklist', [])
                    self.institution.generic_terms = institution_cfg.get('generic_terms', [])

                # 支持 'burst_detection' 或 'burst' 键名
                burst_cfg = cfg_dict.get('burst_detection', cfg_dict.get('burst', {}))
                if burst_cfg:
                    self.burst.s_param = burst_cfg.get('s_param', 2.0)
                    self.burst.gamma_param = burst_cfg.get('gamma_param', 1.0)
                    self.burst.min_burst_length = burst_cfg.get('min_burst_length', 2)
                
                if 'report' in cfg_dict:
                    r = cfg_dict['report']
                    self.report.title = r.get('title', "文献计量学分析报告")
                    self.report.include_clustering = r.get('include_clustering', True)

                if 'output_control' in cfg_dict:
                    o = cfg_dict['output_control']
                    # 动态设置属性，避免写一堆赋值语句
                    for key, value in o.items():
                        if hasattr(self.output_control, key):
                            setattr(self.output_control, key, value)

        except Exception as e:
            print(f"[Config] Error loading YAML: {e}")

    def apply_settings(self):
        """应用所有配置设置"""
        if self.font_manager:
            self.font_manager.configure_matplotlib()
            
    def get_color_scheme(self, n: int = 5) -> List[Tuple[float, ...]]:
        """获取配色方案"""
        from matplotlib import colormaps
        try:
            cmap = colormaps[self.visualization.colormap]
        except:
            cmap = colormaps['viridis']
        return [cmap(i / (n - 1 if n > 1 else 1)) for i in range(n)]


# 全局配置实例
config = BibliometricConfig()

def get_config() -> BibliometricConfig:
    """获取全局配置实例"""
    return config

def configure_analysis(config_path: Optional[str] = None):
    """初始化分析环境配置"""
    if config_path and os.path.exists(config_path):
        config.load_from_yaml(config_path)
    elif config_path:
        print(f"[Config] Error: Config file not found: {config_path}")
        
    config.apply_settings()


def generate_config_template(output_path: str = "analysis_config_template.yaml", language: str = "zh") -> str:
    """
    生成 YAML 配置文件模板
    
    创建一个包含所有配置项默认值的 YAML 模板文件，
    用户可以直接在此模板上修改参数。
    
    Args:
        output_path: 输出文件路径
        language: 语言设置，"zh" 为中文，"en" 为英文
        
    Returns:
        生成的文件路径
    """
    
    # 根据语言选择配置内容
    if language == "en":
        header_comment = """# Bibliometric Analysis Configuration File Template
# Generated: {timestamp}
# 
# Usage Instructions:
# 1. Copy this file to analysis_config.yaml
# 2. Modify the parameters below according to your needs
# 3. Run analysis with: --config analysis_config.yaml"""
        
        data_section = """# ==================== Data Path Configuration ====================
data:
  # Input BibTeX file path (required)
  # Example: "refs/scored_included.bib"
  input_bib: "refs/scored_included.bib"
  
  # Output directory path
  output_dir: "refs/plots"
  
  # Thesaurus file path (optional, for keyword normalization)
  # Example: "data/thesaurus_wos_cleaned.json"
  thesaurus: null"""
        
        viz_section = """# ==================== Visualization Configuration ====================
visualization:
  # Figure resolution (DPI)
  figure_dpi: 300
  
  # Figure format: png, jpg, pdf, svg
  figure_format: "png"
  
  # Default figure size [width, height] (inches)
  default_figsize: [12, 8]
  
  # Vector format
  vector_format: "svg"
  
  # Enable vector output
  enable_vector_output: true
  
  # Vector DPI
  vector_dpi: 300
  
  # Label font size
  label_fontsize: 12
  
  # Title font size
  title_fontsize: 16
  
  # Bounding box: tight or None
  bbox_inches: "tight"
  
  # Colormap: viridis, plasma, inferno, magma, cividis, tab10, tab20
  colormap: "viridis"
  
  # Font family priority (English fonts)
  font_family_priority:
    - "Arial"
    - "Helvetica"
    - "DejaVu Sans"
    - "Times New Roman"
"""

        trend_section = """# ==================== Trend Analysis Configuration ====================
trend:
  # Start year (null for auto-detection)
  start_year: null
  
  # End year (null for auto-detection)
  end_year: null
  
  # Plot growth rate
  plot_growth_rate: true"""
        
        analysis_section = """# ==================== Analysis Parameters Configuration ====================
analysis:
  # Top N authors to display
  top_n_authors: 10
  
  # Top N journals to display
  top_n_journals: 10
  
  # Top N keywords to display
  top_n_keywords: 20
  
  # Top N institutions to display
  top_n_institutions: 15
  
  # Top N countries to display
  top_n_countries: 15
  
  # Top N highly cited papers to display
  top_n_cited_papers: 10"""
        
        network_section = """# ==================== Network Analysis Configuration ====================
network:
  # Maximum nodes in network graph
  max_nodes: 50
  
  # Collaboration network threshold (minimum collaborations)
  collaboration_threshold: 2
  
  # Co-occurrence network threshold (minimum co-occurrences)
  cooccurrence_threshold: 2
  
  # Layout parameter k (larger = more dispersed)
  layout_k: 0.5
  
  # Node size range [min, max]
  node_size_range: [200, 1000]
  
  # Layout random seed (for reproducibility)
  layout_seed: 42
  
  # Edge transparency (0-1)
  edge_alpha: 0.4
  
  # Minimum node size
  min_node_size: 200
  
  # Component spacing
  component_spacing: 2.0
  
  # Minimum node distance (0 to disable)
  min_node_distance: 0.0"""
        
        keyword_section = """# ==================== Keyword Analysis Configuration ====================
keyword:
  # Minimum frequency threshold
  min_frequency: 5"""
        
        institution_section = """# ==================== Institution Analysis Configuration ====================
institution:
  # Institution blacklist (institutions to exclude)
  blacklist: []
  
  # Generic terms to filter out (English)
  generic_terms:
    - "University"
    - "College"
    - "Hospital"
    - "Institute"
    - "Center"
    - "Centre"
    - "School"
    - "Department"
    - "Faculty"
    - "Division"
    - "Unit"
    - "Laboratory"
    - "Lab"
    - "Clinic"
"""

        burst_section = """# ==================== Burst Detection Configuration ====================
burst_detection:
  # Kleinberg algorithm s parameter (controls state transition cost)
  s_param: 2.0
  
  # Kleinberg algorithm gamma parameter (controls burst intensity)
  gamma_param: 1.0
  
  # Minimum burst duration (years)
  min_burst_length: 2"""
        
        report_section = """# ==================== Report Configuration ====================
report:
  # Report title
  title: "Bibliometric Analysis Report"
  
  # Report language: zh (Chinese), en (English)
  language: "en"
  
  # Include clustering analysis
  include_clustering: true"""
        
        output_section = """# ==================== Output Control Configuration ====================
# Control which charts to generate (true/false)
output_control:
  # Trend analysis
  plot_trend: true
  plot_growth: true
  
  # Author analysis
  plot_author_bar: true
  plot_author_network: true
  plot_lotka: true
  
  # Journal analysis
  plot_journal_bar: true
  plot_journal_dist: true
  
  # Keyword analysis
  plot_keyword_bar: true
  plot_keyword_cloud: true
  plot_keyword_network: true
  plot_keyword_burst: true
  
  # Institution analysis
  plot_institution_bar: true
  plot_country_bar: true
  
  # Citation analysis
  plot_citation_dist: true
  plot_citation_trend: true"""
        
    else:  # 中文默认
        header_comment = """# 文献计量学分析配置文件模板
# 生成时间: {timestamp}
# 
# 使用说明:
# 1. 复制此文件为 analysis_config.yaml
# 2. 根据你的需求修改以下参数
# 3. 运行分析时指定: --config analysis_config.yaml"""
        
        data_section = """# ==================== 数据路径配置 ====================
data:
  # 输入 BibTeX 文件路径 (必填)
  # 示例: "refs/scored_included.bib"
  input_bib: "refs/scored_included.bib"
  
  # 输出目录路径
  output_dir: "refs/plots"
  
  # 词表文件路径 (可选，用于关键词规范化)
  # 示例: "data/thesaurus_cnki_top1000_cleaned.json"
  thesaurus: null"""
        
        viz_section = """# ==================== 可视化配置 ====================
visualization:
  # 图片分辨率 (DPI)
  figure_dpi: 300
  
  # 图片格式: png, jpg, pdf, svg
  figure_format: "png"
  
  # 默认图片尺寸 [宽, 高] (英寸)
  default_figsize: [12, 8]
  
  # 矢量图格式
  vector_format: "svg"
  
  # 是否启用矢量输出
  enable_vector_output: true
  
  # 矢量图 DPI
  vector_dpi: 300
  
  # 标签字体大小
  label_fontsize: 12
  
  # 标题字体大小
  title_fontsize: 16
  
  # 边界裁剪: tight 或 None
  bbox_inches: "tight"
  
  # 颜色映射方案: viridis, plasma, inferno, magma, cividis, tab10, tab20
  colormap: "viridis"
  
  # 字体优先级列表 (按优先级排序)
  font_family_priority:
    - "Microsoft YaHei"
    - "SimHei"
    - "WenQuanYi Zen Hei"
"""

        trend_section = """# ==================== 趋势分析配置 ====================
trend:
  # 起始年份 (null 表示自动检测)
  start_year: null
  
  # 结束年份 (null 表示自动检测)
  end_year: null
  
  # 是否绘制增长率图
  plot_growth_rate: true"""
        
        analysis_section = """# ==================== 分析参数配置 ====================
analysis:
  # 显示前 N 位作者
  top_n_authors: 10
  
  # 显示前 N 种期刊
  top_n_journals: 10
  
  # 显示前 N 个关键词
  top_n_keywords: 20
  
  # 显示前 N 个机构
  top_n_institutions: 15
  
  # 显示前 N 个国家
  top_n_countries: 15
  
  # 显示前 N 篇高被引论文
  top_n_cited_papers: 10"""
        
        network_section = """# ==================== 网络分析配置 ====================
network:
  # 网络图最大节点数
  max_nodes: 50
  
  # 合作网络阈值 (最小合作次数)
  collaboration_threshold: 2
  
  # 共现网络阈值 (最小共现次数)
  cooccurrence_threshold: 2
  
  # 布局参数 k 值 (越大节点越分散)
  layout_k: 0.5
  
  # 节点大小范围 [最小, 最大]
  node_size_range: [200, 1000]
  
  # 布局随机种子 (保证可重复性)
  layout_seed: 42
  
  # 边透明度 (0-1)
  edge_alpha: 0.4
  
  # 最小节点大小
  min_node_size: 200
  
  # 连通分量间距
  component_spacing: 2.0
  
  # 节点最小距离 (0 表示禁用)
  min_node_distance: 0.0"""
        
        keyword_section = """# ==================== 关键词分析配置 ====================
keyword:
  # 最小词频阈值
  min_frequency: 5"""
        
        institution_section = """# ==================== 机构分析配置 ====================
institution:
  # 机构黑名单 (将被排除的机构)
  blacklist: []
  
  # 通用术语列表 (将被过滤的通用词)
  generic_terms:
    - "大学"
    - "学院"
    - "医院"
    - "研究所"
    - "中心"
    - "实验室"
"""

        burst_section = """# ==================== 突现检测配置 ====================
burst_detection:
  # Kleinberg 算法 s 参数 (控制状态转换成本)
  s_param: 2.0
  
  # Kleinberg 算法 gamma 参数 (控制突现强度)
  gamma_param: 1.0
  
  # 最小突现持续时间 (年)
  min_burst_length: 2"""
        
        report_section = """# ==================== 报告配置 ====================
report:
  # 报告标题
  title: "文献计量学分析报告"
  
  # 报告语言: zh (中文), en (英文)
  language: "zh"
  
  # 是否包含聚类分析
  include_clustering: true"""
        
        output_section = """# ==================== 输出控制配置 ====================
# 控制是否生成特定图表 (true/false)
output_control:
  # 趋势分析
  plot_trend: true
  plot_growth: true
  
  # 作者分析
  plot_author_bar: true
  plot_author_network: true
  plot_lotka: true
  
  # 期刊分析
  plot_journal_bar: true
  plot_journal_dist: true
  
  # 关键词分析
  plot_keyword_bar: true
  plot_keyword_cloud: true
  plot_keyword_network: true
  plot_keyword_burst: true
  
  # 机构分析
  plot_institution_bar: true
  plot_country_bar: true
  
  # 引文分析
  plot_citation_dist: true
  plot_citation_trend: true"""
    
    # 组合模板
    template = f"""{header_comment}

{data_section}

{viz_section}

{trend_section}

{analysis_section}

{network_section}

{keyword_section}

{institution_section}

{burst_section}

{report_section}

{output_section}
"""
    
    from datetime import datetime
    content = template.format(timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    from datetime import datetime
    content = template.format(timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    lang_name = "英文" if language == "en" else "中文"
    print(f"[Config] {lang_name}配置文件模板已生成: {output_path}")
    print(f"[Config] 请复制此文件并根据需要修改参数")
    return output_path
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"[Config] 配置文件模板已生成: {output_path}")
    print(f"[Config] 请复制此文件并根据需要修改参数")
    return output_path


# 如果直接运行此脚本，生成模板
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="生成文献计量学分析配置文件模板")
    parser.add_argument(
        "--output", 
        "-o",
        default="analysis_config_template.yaml",
        help="输出文件路径 (默认: analysis_config_template.yaml)"
    )
    parser.add_argument(
        "--language",
        "-l",
        choices=["zh", "en"],
        default="zh",
        help="配置文件语言: zh (中文), en (英文) (默认: zh)"
    )
    args = parser.parse_args()
    generate_config_template(args.output, args.language)




