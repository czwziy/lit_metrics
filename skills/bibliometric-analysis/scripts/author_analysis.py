"""
作者分析模块

提供作者生产力分析、合作网络构建与可视化、H-index计算、同名作者消歧等功能。
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from collections import Counter
from typing import Dict, List, Tuple, Optional
import numpy as np

from config import get_config
from exceptions import (
    DataValidationError, 
    safe_int_conversion,
    validate_dataframe
)
from utils import (
    build_network_edges,
    build_networkx_graph,
    filter_graph_by_degree,
    calculate_node_positions,
    truncate_string
)
from visualizer import NetworkVisualizer
from author_disambiguation import AuthorDisambiguator, process_author_affiliations


class AuthorAnalyzer:
    """
    作者分析器
    
    用于分析作者生产力、构建合作网络、计算H-index等指标。
    
    Attributes:
        df: 包含文献数据的DataFrame
        author_publications: 作者发文量统计
        author_collaboration: 作者合作网络
        disambiguator: 作者消歧器实例
        ambiguous_authors: 检测到的同名作者列表
        author_affiliation_table: 作者-单位关联表
    """
    
    def __init__(self, df: pd.DataFrame, enable_disambiguation: bool = True):
        """
        初始化作者分析器
        
        Args:
            df: 包含文献数据的DataFrame，必须包含 'authors_list' 列
            enable_disambiguation: 是否启用同名作者检测（默认True）
        
        Raises:
            DataValidationError: 当输入数据缺少必需列时
        """
        validate_dataframe(df, required_columns=['authors_list'])
        self.df = df
        self.author_publications: Optional[pd.DataFrame] = None
        self.author_collaboration: Optional[nx.Graph] = None
        self.config = get_config()
        self.visualizer = NetworkVisualizer(self.config)
        
        # 初始化消歧器
        self.disambiguator: Optional[AuthorDisambiguator] = None
        self.ambiguous_authors: List[str] = []
        self.author_affiliation_table: Optional[pd.DataFrame] = None
        
        if enable_disambiguation and 'affiliations' in df.columns:
            self._init_disambiguation()
    
    def _init_disambiguation(self):
        """初始化作者消歧功能"""
        try:
            self.disambiguator = AuthorDisambiguator(self.df)
            self.ambiguous_authors = self.disambiguator.detect_ambiguous_authors()
            self.author_affiliation_table = self.disambiguator.generate_author_affiliation_table()
            
            if self.ambiguous_authors:
                print(f"[警告] 检测到 {len(self.ambiguous_authors)} 位疑似同名作者")
                print("建议查看 author_affiliations.csv 进行人工核实")
        except Exception as e:
            print(f"[信息] 作者消歧初始化失败（可能缺少单位信息）: {e}")
    
    def get_author_affiliations(self, author: str) -> List[str]:
        """
        获取作者的单位信息
        
        Args:
            author: 作者姓名
            
        Returns:
            单位列表
        """
        if self.disambiguator and author in self.disambiguator.author_affiliations:
            return list(self.disambiguator.author_affiliations[author])
        return []
    
    def save_author_affiliation_table(self, output_path: str):
        """
        保存作者-单位关联表
        
        Args:
            output_path: 输出文件路径
        """
        if self.author_affiliation_table is not None:
            self.author_affiliation_table.to_csv(output_path, index=False, encoding='utf-8-sig')
            print(f"作者-单位关联表已保存: {output_path}")
        else:
            print("[警告] 未生成作者-单位关联表（可能缺少单位信息）")
    
    def analyze_productivity(self, top_n: int = 20) -> pd.DataFrame:
        """
        分析作者生产力
        
        Args:
            top_n: 返回前N位高产作者
        
        Returns:
            包含作者和发文量的DataFrame
        """
        author_counts: List[str] = []
        
        for authors in self.df['authors_list']:
            author_counts.extend(authors)
        
        author_counter = Counter(author_counts)
        self.author_publications = pd.DataFrame([
            {'author': author, 'publications': count}
            for author, count in author_counter.most_common(top_n)
        ])
        
        return self.author_publications
    
    def build_collaboration_network(self, threshold: int = 2) -> nx.Graph:
        """
        构建作者合作网络
        
        使用优化的网络构建算法（基于 itertools.combinations）。
        
        Args:
            threshold: 最小合作次数阈值
        
        Returns:
            作者合作网络图
        """
        edge_weights = build_network_edges(
            self.df['authors_list'].tolist(),
            min_weight=threshold
        )
        
        G = build_networkx_graph(edge_weights, min_weight=threshold)
        
        # 移除孤立节点
        nodes_to_remove = [node for node, degree in G.degree() if degree == 0]
        G.remove_nodes_from(nodes_to_remove)
        
        self.author_collaboration = G
        return G
    
    def plot_top_authors(self, output_path: Optional[str] = None, 
                         figsize: Tuple[int, int] = (14, 10), 
                         top_n: int = 20,
                         use_smart_id: bool = True,
                         highlight_ambiguous: bool = True) -> None:
        """
        绘制高产作者柱状图（增强版）
        
        支持智能标识符显示和同名作者高亮。
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示前N位作者
            use_smart_id: 是否使用智能标识符（作者名+单位/地理位置）
            highlight_ambiguous: 是否高亮显示疑似同名作者
        """
        if self.author_publications is None or len(self.author_publications) != top_n:
            self.analyze_productivity(top_n)
        
        # 准备数据
        plot_data = self.author_publications.copy()
        
        # 添加智能标识符和单位信息
        if use_smart_id and self.disambiguator:
            plot_data['smart_id'] = plot_data['author'].apply(
                lambda x: self.disambiguator.generate_smart_author_id(x)
            )
            plot_data['is_ambiguous'] = plot_data['author'].apply(
                lambda x: x in self.ambiguous_authors
            )
            plot_data['main_affiliation'] = plot_data['author'].apply(
                lambda x: self.disambiguator._get_main_affiliation(x)
            )
            display_column = 'smart_id'
        else:
            plot_data['is_ambiguous'] = False
            display_column = 'author'
        
        # 反转数据以使排名第一的作者显示在最主要位置（顶部）
        plot_data = plot_data.iloc[::-1].reset_index(drop=True)
        
        # 创建图形
        fig, ax = plt.subplots(figsize=figsize)
        
        # 设置颜色：同名作者用红色，其他用渐变色
        if highlight_ambiguous and any(plot_data['is_ambiguous']):
            colors = []
            for is_ambig in plot_data['is_ambiguous']:
                if is_ambig:
                    colors.append('#E74C3C')  # 红色标记同名作者
                else:
                    colors.append('#3498DB')  # 蓝色
        else:
            colors = plt.cm.viridis(np.linspace(0, 0.8, len(plot_data)))
        
        # 截断过长的标签
        labels = []
        for idx, row in plot_data.iterrows():
            label = truncate_string(row[display_column], max_length=40)
            if row['is_ambiguous']:
                label = f"⚠️ {label}"
            labels.append(label)
        
        bars = ax.barh(range(len(plot_data)), 
                       plot_data['publications'],
                       color=colors, 
                       edgecolor='navy',
                       linewidth=0.5)
        
        ax.set_yticks(range(len(plot_data)))
        ax.set_yticklabels(labels, fontsize=10)
        ax.set_xlabel('发文量', fontsize=self.config.visualization.label_fontsize)
        ax.set_ylabel('作者', fontsize=self.config.visualization.label_fontsize)
        ax.set_title(f'Top {top_n} 高产作者', 
                    fontsize=self.config.visualization.title_fontsize, 
                    fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        
        # 添加数值标签
        for i, (bar, count) in enumerate(zip(bars, plot_data['publications'])):
            ax.text(count + 0.1, i, str(count), 
                   va='center', fontsize=10, fontweight='bold')
        
        # 添加图例
        if highlight_ambiguous and any(plot_data['is_ambiguous']):
            from matplotlib.patches import Patch
            legend_elements = [
                Patch(facecolor='#E74C3C', edgecolor='navy', label='⚠️ 疑似同名作者'),
                Patch(facecolor='#3498DB', edgecolor='navy', label='正常作者')
            ]
            ax.legend(handles=legend_elements, loc='lower right', fontsize=10)
        
        # 添加说明文字
        if any(plot_data['is_ambiguous']):
            ambiguous_count = sum(plot_data['is_ambiguous'])
            fig.text(0.5, 0.02, 
                    f'注：检测到 {ambiguous_count} 位疑似同名作者（红色标记），建议核实', 
                    ha='center', fontsize=9, style='italic', color='gray')
            plt.subplots_adjust(bottom=0.1)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, 
                       dpi=self.config.visualization.figure_dpi, 
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def plot_collaboration_network(self, output_path: Optional[str] = None, 
                                   figsize: Tuple[int, int] = (14, 10), 
                                   threshold: int = 2, 
                                   max_nodes: int = 50,
                                   min_distance: float = 0.15) -> None:
        """
        绘制作者合作网络图
        
        优化布局以避免标签重叠和过度留白。
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            threshold: 最小合作次数阈值
            max_nodes: 最大显示节点数
            min_distance: 节点间最小距离（用于调整标签位置避免重叠）
        """
        G = self.build_collaboration_network(threshold)
        
        if len(G.nodes()) == 0:
            print("未找到合作网络（可能需要降低threshold）")
            return
        
        # 按度数过滤节点
        G = filter_graph_by_degree(G, max_nodes=max_nodes)
        
        num_nodes = len(G.nodes())
        
        # 动态调整 k 值：
        # - 节点少时适当增大 k 以避免重叠，但保持整体紧凑
        # - 节点多时使用配置的默认值 (通常 0.5)
        num_nodes = len(G.nodes())
        base_k = self.config.network.layout_k  # 默认 0.5
        
        if num_nodes <= 10:
            k_value = base_k * 2.0  # ~1.0
        elif num_nodes <= 20:
            k_value = base_k * 1.5  # ~0.75
        else:
            k_value = base_k        # 0.5
        
        pos = calculate_node_positions(
            G, 
            k=k_value,
            iterations=100,  # 增加迭代次数以获得更好的布局
            seed=self.config.network.layout_seed,
            scale=1, # 缩放布局以填充更多空间
            component_spacing=self.config.network.component_spacing,
            min_node_distance=self.config.network.min_node_distance
        )
        
        degrees = dict(G.degree())
        node_sizes = [
            degrees[node] * 80 + self.config.network.min_node_size 
            for node in G.nodes()
        ]
        
        node_colors = [degrees[node] for node in G.nodes()]
        
        # 绘制边（先绘制边，节点在上面）
        # 使用直线边，通过调整透明度减少视觉混乱
        nx.draw_networkx_edges(G, pos, width=0.6, 
                              alpha=self.config.network.edge_alpha, 
                              edge_color='gray')
        
        # 绘制节点
        nx.draw_networkx_nodes(G, pos, node_size=node_sizes, 
                              node_color=node_colors, 
                              cmap=plt.cm.YlOrRd, 
                              alpha=0.85,
                              edgecolors='white',
                              linewidths=1.5)
        
        # 准备标签
        labels = {}
        for node in G.nodes():
            # 尝试识别 "Last, First" 格式
            if ',' in node:
                parts = [p.strip() for p in node.split(',')]
                if len(parts) >= 2:
                    # 格式: Last, First Middle -> Last FM
                    last_name = parts[0]
                    first_part = parts[1]
                    #以此类推，取 first_part 中每个词的首字母
                    initials = ''.join(p[0].upper() for p in first_part.split() if p)
                    labels[node] = f"{last_name} {initials}"
                else:
                    labels[node] = node[:15]
            else:
                # 尝试识别 "First Middle Last" 格式 -> Last FM
                parts = node.split()
                if len(parts) >= 2:
                    # 显示姓氏 + 名字首字母 (假设最后一部分是姓)
                    labels[node] = f"{parts[-1]} {''.join(p[0].upper() for p in parts[:-1])}"
                else:
                    labels[node] = node[:12]
        
        # 绘制标签（直接显示在节点中心）
        # 使用 Visualizer 绘图
        self.visualizer.plot_network(
            G,
            output_path=output_path,
            title=f'作者合作网络 (Top Authors)',
            figsize=figsize,
            layout_params={'k': k_value, 'iterations': 100},
            node_size_scale=80.0,
            node_size_base=self.config.network.min_node_size,
            labels=labels
        )
    
    def calculate_author_impact(self) -> pd.DataFrame:
        """
        计算作者影响力指标
        
        包括总被引次数、H-index、篇均被引等指标。
        
        Returns:
            包含作者影响力指标的DataFrame
        """
        author_data: Dict[str, Dict] = {}
        
        for _, row in self.df.iterrows():
            citations = safe_int_conversion(
                row.get('citations', 0), 
                field_name='citations',
                default=0
            )
            
            for author in row['authors_list']:
                if author not in author_data:
                    author_data[author] = {'citations_list': []}
                author_data[author]['citations_list'].append(citations)
        
        impact_list = []
        for author, data in author_data.items():
            citations_list = sorted(data['citations_list'], reverse=True)
            publications = len(citations_list)
            total_citations = sum(citations_list)
            
            # 计算 H-index
            h_index = 0
            for i, c in enumerate(citations_list):
                if c >= i + 1:
                    h_index = i + 1
                else:
                    break
            
            impact_list.append({
                'author': author,
                'publications': publications,
                'total_citations': total_citations,
                'avg_citations': total_citations / publications if publications > 0 else 0,
                'h_index': h_index
            })
        
        impact_df = pd.DataFrame(impact_list)
        impact_df = impact_df.sort_values(
            ['h_index', 'total_citations'], 
            ascending=False
        ).reset_index(drop=True)
        
        return impact_df
    
    def plot_lotkas_law(self, output_path: Optional[str] = None, 
                        figsize: Tuple[int, int] = (10, 6)) -> None:
        """
        验证并绘制洛特卡定律
        
        洛特卡定律指出：发表n篇论文的作者数量约为发表1篇论文作者数量的1/n²。
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        if self.author_publications is None:
            self.analyze_productivity(top_n=self.config.analysis.lotka_max_publications)
        
        prod_counts = self.author_publications['publications'].value_counts().sort_index()
        x = prod_counts.index.to_numpy()
        y = prod_counts.values
        
        plt.figure(figsize=figsize)
        plt.loglog(x, y, 'o', color='crimson', label='Observed Data', markersize=6)
        
        # 在 log-log 空间拟合直线
        log_x = np.log10(x)
        log_y = np.log10(y)
        coeffs = np.polyfit(log_x, log_y, 1)
        poly = np.poly1d(coeffs)
        y_fit = 10**poly(log_x)
        
        plt.plot(x, y_fit, 'b--', label=f'Fit (Slope={coeffs[0]:.2f}, Theoretical≈-2)')
        
        # 添加理论线（斜率=-2）
        theoretical_y = y[0] / (x ** 2) * (x[0] ** 2)
        plt.plot(x, theoretical_y, 'g:', label='Theoretical (Slope=-2)', alpha=0.7)
        
        plt.xlabel('发文量 (对数尺度)', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('作者数 (对数尺度)', fontsize=self.config.visualization.label_fontsize)
        plt.title('洛特卡定律验证', 
                 fontsize=self.config.visualization.title_fontsize, 
                 fontweight='bold')
        plt.grid(True, which="both", ls="-", alpha=0.3)
        plt.legend()
        
        if output_path:
            plt.savefig(output_path, 
                       dpi=self.config.visualization.figure_dpi, 
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def print_report(self, top_n: int = 20) -> None:
        """
        打印作者分析报告
        
        Args:
            top_n: 显示前N位作者
        """
        print("="*60)
        print("作者分析报告")
        print("="*60)
        
        # 同名作者警告
        if self.ambiguous_authors:
            print(f"\n⚠️  同名作者警告:")
            print(f"   检测到 {len(self.ambiguous_authors)} 位疑似同名作者")
            print(f"   以下作者名对应多个不同单位，可能存在同名合并:")
            for author in self.ambiguous_authors[:10]:  # 显示前10个
                affils = self.get_author_affiliations(author)
                print(f"     - {author} ({len(affils)}个单位)")
            if len(self.ambiguous_authors) > 10:
                print(f"     ... 还有 {len(self.ambiguous_authors) - 10} 位")
            print(f"\n   建议: 查看 author_affiliations.csv 进行人工核实")
            print("-" * 60)
        
        prod_df = self.analyze_productivity(top_n)
        print(f"\nTop {top_n} 高产作者:")
        
        # 添加单位信息到高产作者表
        if self.disambiguator:
            prod_df['affiliations'] = prod_df['author'].apply(
                lambda x: '; '.join(self.get_author_affiliations(x)[:2])  # 只显示前2个单位
            )
            prod_df['warning'] = prod_df['author'].apply(
                lambda x: '⚠️同名' if x in self.ambiguous_authors else ''
            )
        
        print(prod_df.to_string(index=False))
        
        impact_df = self.calculate_author_impact()
        print(f"\nTop 10 H-index 作者:")
        print(impact_df[['author', 'h_index', 'total_citations', 'publications']].head(10).to_string(index=False))
        
        G = self.build_collaboration_network(threshold=2)
        print(f"\n合作网络统计:")
        print(f"  作者总数: {len(G.nodes())}")
        print(f"  合作关系数: {len(G.edges())}")
        print(f"  网络密度: {nx.density(G):.4f}")
        
        if len(G.nodes()) > 0:
            centrality = nx.degree_centrality(G)
            top_central = sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:5]
            print(f"\nTop 5 中心性作者:")
            for author, centr in top_central:
                print(f"  {author}: {centr:.4f}")
        
        # 添加说明
        print("\n" + "="*60)
        print("说明:")
        print("  ⚠️同名 - 表示该作者名对应多个不同单位，可能存在同名作者")
        print("="*60)


if __name__ == "__main__":
    from data_loader import BibDataLoader
    from config import configure_analysis
    
    # 初始化配置
    configure_analysis()
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = AuthorAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_top_authors("refs/plots/top_authors.png", top_n=20)
    analyzer.plot_collaboration_network("refs/plots/author_collaboration.png", threshold=2)
