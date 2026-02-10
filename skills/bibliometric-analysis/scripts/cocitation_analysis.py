"""
共被引分析模块 (Co-citation Analysis)

提供文献共被引分析功能，用于识别研究前沿和知识结构。
共被引分析是文献计量学中识别研究主题和学术流派的核心方法。

Reference:
    Small, H. (1973). Co-citation in the scientific literature.
    Journal of the American Society for Information Science, 24(4), 265-269.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
from collections import defaultdict, Counter
from typing import Dict, List, Tuple, Optional, Set
from itertools import combinations

from config import get_config
from exceptions import DataValidationError, validate_dataframe
from utils import calculate_node_positions
from visualizer import NetworkVisualizer

# 可选依赖处理
try:
    import community.community_louvain as community_louvain
    HAS_LOUVAIN = True
except ImportError:
    HAS_LOUVAIN = False
    community_louvain = None


class CocitationAnalyzer:
    """
    共被引分析器
    
    用于分析文献之间的共被引关系，识别研究前沿和知识基础。
    
    Attributes:
        df: 包含文献数据的DataFrame
        cocitation_matrix: 共被引矩阵
        cocitation_network: 共被引网络
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        初始化共被引分析器
        
        Args:
            df: 包含文献数据的DataFrame，需要有 'ID' 和 'references' 列
        """
        validate_dataframe(df, required_columns=['ID'])
        self.df = df.copy()
        self.config = get_config()
        self.visualizer = NetworkVisualizer(self.config)
        self.cocitation_matrix: Optional[pd.DataFrame] = None
        self.cocitation_network: Optional[nx.Graph] = None
    
    def parse_references(self, ref_column: str = 'references') -> Dict[str, List[str]]:
        """
        解析参考文献列表
        
        Args:
            ref_column: 参考文献列名
        
        Returns:
            文献ID到参考文献列表的映射
        """
        paper_refs = {}
        
        for _, row in self.df.iterrows():
            paper_id = row['ID']
            refs = row.get(ref_column, '')
            
            if pd.isna(refs) or not refs:
                paper_refs[paper_id] = []
                continue
            
            # 支持多种分隔符
            if isinstance(refs, str):
                ref_list = [r.strip() for r in refs.replace(';', ',').split(',') if r.strip()]
            elif isinstance(refs, list):
                ref_list = refs
            else:
                ref_list = []
            
            paper_refs[paper_id] = ref_list
        
        return paper_refs
    
    def build_cocitation_matrix(self, ref_column: str = 'references',
                                 min_cocitation: int = 2) -> pd.DataFrame:
        """
        构建共被引矩阵
        
        Args:
            ref_column: 参考文献列名
            min_cocitation: 最小共被引次数阈值
        
        Returns:
            共被引矩阵DataFrame
        """
        paper_refs = self.parse_references(ref_column)
        
        # 统计每篇参考文献被哪些论文引用
        ref_to_papers: Dict[str, Set[str]] = defaultdict(set)
        for paper_id, refs in paper_refs.items():
            for ref in refs:
                ref_to_papers[ref].add(paper_id)
        
        # 计算共被引次数
        cocitation_counts: Dict[Tuple[str, str], int] = Counter()
        
        for ref, papers in ref_to_papers.items():
            if len(papers) < 2:
                continue
            
            # 所有引用该文献的论文对都形成共被引
            for paper_pair in combinations(sorted(papers), 2):
                cocitation_counts[paper_pair] += 1
        
        # 过滤低共被引
        filtered_counts = {k: v for k, v in cocitation_counts.items() if v >= min_cocitation}
        
        if not filtered_counts:
            print(f"警告: 未找到共被引关系（阈值={min_cocitation}）")
            self.cocitation_matrix = pd.DataFrame()
            return self.cocitation_matrix
        
        # 构建矩阵
        papers = sorted(set([p for pair in filtered_counts.keys() for p in pair]))
        matrix = pd.DataFrame(0, index=papers, columns=papers)
        
        for (p1, p2), count in filtered_counts.items():
            matrix.loc[p1, p2] = count
            matrix.loc[p2, p1] = count
        
        self.cocitation_matrix = matrix
        return matrix
    
    def build_cocitation_network(self, ref_column: str = 'references',
                                  min_cocitation: int = 2,
                                  max_nodes: int = 50) -> nx.Graph:
        """
        构建共被引网络
        
        Args:
            ref_column: 参考文献列名
            min_cocitation: 最小共被引次数
            max_nodes: 最大节点数
        
        Returns:
            共被引网络图
        """
        if self.cocitation_matrix is None:
            self.build_cocitation_matrix(ref_column, min_cocitation)
        
        if self.cocitation_matrix.empty:
            return nx.Graph()
        
        G = nx.Graph()
        
        # 添加边
        papers = self.cocitation_matrix.index
        for i, p1 in enumerate(papers):
            for p2 in papers[i+1:]:
                weight = self.cocitation_matrix.loc[p1, p2]
                if weight > 0:
                    G.add_edge(p1, p2, weight=weight)
        
        # 限制节点数
        if len(G.nodes()) > max_nodes:
            degrees = dict(G.degree())
            top_nodes = sorted(degrees.items(), key=lambda x: x[1], reverse=True)[:max_nodes]
            G = G.subgraph([n for n, _ in top_nodes]).copy()
        
        self.cocitation_network = G
        return G
    
    def identify_cocitation_clusters(self, ref_column: str = 'references',
                                      min_cocitation: int = 2) -> Dict[str, int]:
        """
        识别共被引聚类（知识基础）
        
        使用社区发现算法识别不同的研究主题。
        
        Args:
            ref_column: 参考文献列名
            min_cocitation: 最小共被引次数
        
        Returns:
            节点到聚类ID的映射
        """
        G = self.build_cocitation_network(ref_column, min_cocitation)
        
        if len(G.nodes()) == 0:
            return {}
        
        if HAS_LOUVAIN and community_louvain:
            partition = community_louvain.best_partition(G, weight='weight')
            return partition
        else:
            print("警告: 未安装python-louvain，无法识别聚类")
            return {node: 0 for node in G.nodes()}
    
    def get_highly_cocited_pairs(self, top_n: int = 20) -> pd.DataFrame:
        """
        获取高共被引文献对
        
        Args:
            top_n: 返回前N对
        
        Returns:
            高共被引文献对DataFrame
        """
        if self.cocitation_matrix is None or self.cocitation_matrix.empty:
            return pd.DataFrame()
        
        pairs = []
        papers = self.cocitation_matrix.index
        
        for i, p1 in enumerate(papers):
            for p2 in papers[i+1:]:
                count = self.cocitation_matrix.loc[p1, p2]
                if count > 0:
                    pairs.append({
                        'paper1': p1,
                        'paper2': p2,
                        'cocitation_count': count
                    })
        
        pairs_df = pd.DataFrame(pairs)
        if pairs_df.empty:
            return pairs_df
        
        return pairs_df.sort_values('cocitation_count', ascending=False).head(top_n)
    
    def calculate_cocitation_centrality(self) -> pd.DataFrame:
        """
        计算共被引中心性指标
        
        Returns:
            中心性指标DataFrame
        """
        if self.cocitation_network is None:
            return pd.DataFrame()
        
        G = self.cocitation_network
        
        centrality_metrics = {
            'degree_centrality': nx.degree_centrality(G),
            'betweenness_centrality': nx.betweenness_centrality(G, weight='weight'),
            'closeness_centrality': nx.closeness_centrality(G),
            'eigenvector_centrality': nx.eigenvector_centrality(G, weight='weight', max_iter=1000)
        }
        
        result = pd.DataFrame(centrality_metrics)
        result.index.name = 'paper_id'
        result = result.reset_index()
        
        return result.sort_values('degree_centrality', ascending=False)
    
    def identify_research_fronts(self, ref_column: str = 'references',
                                  year_column: str = 'year',
                                  min_cocitation: int = 2,
                                  recent_years: int = 5) -> pd.DataFrame:
        """
        识别研究前沿
        
        基于高共被引且较新的文献识别研究前沿。
        
        Args:
            ref_column: 参考文献列名
            year_column: 年份列名
            min_cocitation: 最小共被引次数
            recent_years: 近N年
        
        Returns:
            研究前沿文献DataFrame
        """
        current_year = pd.Timestamp.now().year
        cutoff_year = current_year - recent_years
        
        # 获取共被引中心性
        centrality_df = self.calculate_cocitation_centrality()
        
        if centrality_df.empty:
            return pd.DataFrame()
        
        # 合并年份信息
        centrality_df = centrality_df.merge(
            self.df[['ID', year_column]],
            left_on='paper_id',
            right_on='ID',
            how='left'
        )
        
        # 筛选近期高中心性文献
        recent_high_centrality = centrality_df[
            (centrality_df[year_column] >= cutoff_year) |
            (centrality_df['degree_centrality'] > centrality_df['degree_centrality'].quantile(0.8))
        ]
        
        return recent_high_centrality.sort_values('degree_centrality', ascending=False)
    
    def plot_cocitation_network(self, output_path: Optional[str] = None,
                                 figsize: Tuple[int, int] = (14, 10),
                                 ref_column: str = 'references',
                                 min_cocitation: int = 2,
                                 max_nodes: int = 50) -> None:
        """
        绘制共被引网络图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            ref_column: 参考文献列名
            min_cocitation: 最小共被引次数
            max_nodes: 最大节点数
        """
        G = self.build_cocitation_network(ref_column, min_cocitation, max_nodes)
        
        if len(G.nodes()) == 0:
            print("共被引网络为空，无法绘制")
            return
        
        # 识别聚类
        partition = self.identify_cocitation_clusters(ref_column, min_cocitation)
        
        # 使用 Visualizer 绘图
        self.visualizer.plot_network(
            G,
            output_path=output_path,
            title=f'文献共被引网络 (Min Cocitation >= {min_cocitation})',
            figsize=figsize,
            partition=partition,
            node_size_scale=100.0,
            node_size_base=300.0
        )
    
    def plot_cocitation_heatmap(self, output_path: Optional[str] = None,
                                 figsize: Tuple[int, int] = (12, 10),
                                 max_papers: int = 30) -> None:
        """
        绘制共被引热力图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            max_papers: 最大显示文献数
        """
        if self.cocitation_matrix is None or self.cocitation_matrix.empty:
            print("共被引矩阵为空，无法绘制热力图")
            return
        
        # 选择高共被引的文献
        matrix = self.cocitation_matrix.copy()
        if len(matrix) > max_papers:
            # 按总共被引次数排序
            total_cocitations = matrix.sum(axis=1).sort_values(ascending=False)
            top_papers = total_cocitations.head(max_papers).index
            matrix = matrix.loc[top_papers, top_papers]
        
        plt.figure(figsize=figsize)

        # 只显示下三角
        mask = np.triu(np.ones_like(matrix, dtype=bool), k=1)
        masked_matrix = matrix.where(~mask, 0)

        plt.imshow(masked_matrix, cmap='YlOrRd', aspect='auto')
        plt.colorbar(shrink=0.8)
        
        plt.title('文献共被引热力图', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.xlabel('文献ID', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('文献ID', fontsize=self.config.visualization.label_fontsize)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def print_report(self, ref_column: str = 'references') -> None:
        """
        打印共被引分析报告
        
        Args:
            ref_column: 参考文献列名
        """
        print("="*60)
        print("共被引分析报告 (Co-citation Analysis)")
        print("="*60)
        
        # 构建矩阵
        matrix = self.build_cocitation_matrix(ref_column)
        
        if matrix.empty:
            print("\n未找到共被引关系。可能原因：")
            print("  1. 数据缺少参考文献信息")
            print("  2. 共被引阈值设置过高")
            return
        
        print(f"\n【共被引矩阵统计】")
        print(f"  文献数量: {len(matrix)}")
        print(f"  共被引关系数: {(matrix > 0).sum().sum() // 2}")
        
        # 高共被引对
        print(f"\n【Top 10 高共被引文献对】")
        top_pairs = self.get_highly_cocited_pairs(10)
        if not top_pairs.empty:
            print(top_pairs.to_string(index=False))
        
        # 中心性
        print(f"\n【共被引中心性 Top 10】")
        centrality_df = self.calculate_cocitation_centrality()
        if not centrality_df.empty:
            print(centrality_df.head(10).to_string(index=False))
        
        # 聚类
        print(f"\n【共被引聚类】")
        partition = self.identify_cocitation_clusters(ref_column)
        if partition:
            cluster_counts = Counter(partition.values())
            print(f"  识别到 {len(cluster_counts)} 个知识基础聚类")
            for cluster_id, count in sorted(cluster_counts.items()):
                print(f"    聚类 {cluster_id + 1}: {count} 篇文献")


if __name__ == "__main__":
    from data_loader import BibDataLoader
    from config import configure_analysis
    
    configure_analysis()
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = CocitationAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_cocitation_network("refs/plots/cocitation_network.png")
    analyzer.plot_cocitation_heatmap("refs/plots/cocitation_heatmap.png")
