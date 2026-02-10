#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文献耦合分析模块
实现文献耦合分析功能，用于识别具有相似参考文献的文献群体
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from collections import defaultdict
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.sparse import csr_matrix
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
from sklearn.metrics.pairwise import cosine_similarity
import warnings
warnings.filterwarnings('ignore')

from config import get_config
from utils import calculate_node_positions
from visualizer import NetworkVisualizer


class BibliographicCouplingAnalyzer:
    """文献耦合分析器"""
    
    def __init__(self, df: pd.DataFrame):
        """
        初始化文献耦合分析器
        
        Args:
            df: 包含文献数据的DataFrame，需包含references列
        """
        self.df = df.copy()
        self.config = get_config()
        self.visualizer = NetworkVisualizer(self.config)
        self.coupling_matrix = None
        self.similarity_matrix = None
        self.clusters = None
        self.coupling_strengths = None
        
    def _parse_references(self) -> Dict[str, List[str]]:
        """
        解析参考文献，提取每篇文献引用的文献标识符
        
        Returns:
            Dict: {文献ID: [被引文献标识符列表]}
        """
        ref_dict = {}
        
        for idx, row in self.df.iterrows():
            paper_id = str(row.get('ID', idx))
            refs = row.get('references', '')
            
            if pd.isna(refs) or not refs:
                ref_dict[paper_id] = []
                continue
            
            # 解析参考文献（支持多种分隔符）
            ref_list = []
            if isinstance(refs, str):
                # 尝试不同的分隔符
                for sep in ['; ', ';', '| ', '|', '\n', ', ']:
                    if sep in refs:
                        ref_list = [r.strip() for r in refs.split(sep) if r.strip()]
                        break
                else:
                    ref_list = [refs.strip()] if refs.strip() else []
            elif isinstance(refs, list):
                ref_list = [str(r).strip() for r in refs if str(r).strip()]
            
            ref_dict[paper_id] = ref_list
            
        return ref_dict
    
    def calculate_coupling_matrix(self) -> pd.DataFrame:
        """
        计算文献耦合矩阵
        
        Returns:
            pd.DataFrame: 文献耦合矩阵
        """
        ref_dict = self._parse_references()
        paper_ids = list(ref_dict.keys())
        n_papers = len(paper_ids)
        
        if n_papers == 0:
            return pd.DataFrame()
        
        # 构建引用文献集合
        all_cited = set()
        for refs in ref_dict.values():
            all_cited.update(refs)
        
        # 创建文献-被引文献矩阵
        cited_list = sorted(list(all_cited))
        paper_to_idx = {pid: i for i, pid in enumerate(paper_ids)}
        cited_to_idx = {cited: i for i, cited in enumerate(cited_list)}
        
        # 构建稀疏矩阵
        row_indices = []
        col_indices = []
        
        for paper_id, refs in ref_dict.items():
            paper_idx = paper_to_idx[paper_id]
            for ref in refs:
                if ref in cited_to_idx:
                    row_indices.append(paper_idx)
                    col_indices.append(cited_to_idx[ref])
        
        # 创建稀疏矩阵
        citing_matrix = csr_matrix(
            (np.ones(len(row_indices)), (row_indices, col_indices)),
            shape=(n_papers, len(cited_list))
        )
        
        # 计算文献耦合矩阵（共引文献数量）
        coupling_matrix = citing_matrix.dot(citing_matrix.T).toarray()
        
        # 转换为DataFrame
        self.coupling_matrix = pd.DataFrame(
            coupling_matrix,
            index=paper_ids,
            columns=paper_ids
        )
        
        # 计算Salton指数（余弦相似度）
        # 文献耦合强度 = 共引文献数 / sqrt(文献A引用数 * 文献B引用数)
        ref_counts = np.array([len(refs) for refs in ref_dict.values()])
        ref_counts = ref_counts.reshape(-1, 1)
        
        # 避免除以零
        denominator = np.sqrt(ref_counts.dot(ref_counts.T))
        denominator[denominator == 0] = 1
        
        similarity_matrix = coupling_matrix / denominator
        np.fill_diagonal(similarity_matrix, 0)  # 对角线设为0
        
        self.similarity_matrix = pd.DataFrame(
            similarity_matrix,
            index=paper_ids,
            columns=paper_ids
        )
        
        return self.coupling_matrix
    
    def get_coupling_strengths(self, min_strength: int = 1) -> pd.DataFrame:
        """
        获取文献耦合强度列表
        
        Args:
            min_strength: 最小耦合强度阈值
            
        Returns:
            pd.DataFrame: 耦合强度列表
        """
        if self.coupling_matrix is None:
            self.calculate_coupling_matrix()
        
        coupling_list = []
        paper_ids = self.coupling_matrix.index
        
        for i, paper1 in enumerate(paper_ids):
            for j, paper2 in enumerate(paper_ids):
                if i < j:  # 只取上三角，避免重复
                    strength = self.coupling_matrix.iloc[i, j]
                    if strength >= min_strength:
                        similarity = self.similarity_matrix.iloc[i, j]
                        coupling_list.append({
                            'paper1': paper1,
                            'paper2': paper2,
                            'coupling_strength': int(strength),
                            'salton_index': round(similarity, 4)
                        })
        
        if not coupling_list:
            # 创建空的DataFrame，但保留列名结构
            self.coupling_strengths = pd.DataFrame(columns=['paper1', 'paper2', 'coupling_strength', 'salton_index'])
        else:
            self.coupling_strengths = pd.DataFrame(coupling_list)
            self.coupling_strengths = self.coupling_strengths.sort_values(
                'coupling_strength', ascending=False
            ).reset_index(drop=True)
        
        return self.coupling_strengths
    
    def cluster_papers(self, n_clusters: int = 5, method: str = 'ward') -> pd.DataFrame:
        """
        基于文献耦合对文献进行聚类
        
        Args:
            n_clusters: 聚类数量
            method: 层次聚类方法
            
        Returns:
            pd.DataFrame: 聚类结果
        """
        if self.similarity_matrix is None:
            self.calculate_coupling_matrix()
        
        # 将相似度转换为距离矩阵
        distance_matrix = 1 - self.similarity_matrix.values
        np.fill_diagonal(distance_matrix, 0)
        
        # 确保距离矩阵是对称的且非负
        distance_matrix = (distance_matrix + distance_matrix.T) / 2
        distance_matrix = np.maximum(distance_matrix, 0)
        
        # 层次聚类
        linkage_matrix = linkage(distance_matrix[np.triu_indices_from(distance_matrix, k=1)], 
                                 method=method)
        
        # 分配聚类标签
        cluster_labels = fcluster(linkage_matrix, n_clusters, criterion='maxclust')
        
        # 创建聚类结果DataFrame
        paper_ids = self.similarity_matrix.index
        cluster_df = pd.DataFrame({
            'paper_id': paper_ids,
            'cluster': cluster_labels
        })
        
        # 添加文献信息
        if 'title' in self.df.columns:
            id_to_title = dict(zip(self.df['ID'].astype(str), self.df['title']))
            cluster_df['title'] = cluster_df['paper_id'].map(id_to_title)
        
        if 'year' in self.df.columns:
            id_to_year = dict(zip(self.df['ID'].astype(str), self.df['year']))
            cluster_df['year'] = cluster_df['paper_id'].map(id_to_year)
        
        self.clusters = cluster_df.sort_values(['cluster', 'year'] if 'year' in cluster_df.columns else 'cluster')
        return self.clusters
    
    def get_cluster_summary(self) -> pd.DataFrame:
        """
        获取聚类摘要统计
        
        Returns:
            pd.DataFrame: 聚类摘要
        """
        if self.clusters is None:
            return pd.DataFrame()
        
        summary = []
        
        for cluster_id in sorted(self.clusters['cluster'].unique()):
            cluster_papers = self.clusters[self.clusters['cluster'] == cluster_id]
            
            cluster_info = {
                'cluster_id': cluster_id,
                'paper_count': len(cluster_papers)
            }
            
            if 'year' in cluster_papers.columns:
                years = pd.to_numeric(cluster_papers['year'], errors='coerce').dropna()
                if len(years) > 0:
                    cluster_info['avg_year'] = round(years.mean(), 1)
                    cluster_info['year_range'] = f"{int(years.min())}-{int(years.max())}"
            
            # 计算聚类内平均耦合强度
            paper_ids = cluster_papers['paper_id'].tolist()
            if len(paper_ids) > 1 and self.coupling_matrix is not None:
                sub_matrix = self.coupling_matrix.loc[paper_ids, paper_ids]
                # 获取上三角（不包括对角线）
                upper_tri = np.triu(sub_matrix.values, k=1)
                non_zero = upper_tri[upper_tri > 0]
                if len(non_zero) > 0:
                    cluster_info['avg_coupling_strength'] = round(non_zero.mean(), 2)
                    cluster_info['max_coupling_strength'] = int(non_zero.max())
            
            summary.append(cluster_info)
        
        return pd.DataFrame(summary)
    
    def find_core_papers(self, top_n: int = 10) -> pd.DataFrame:
        """
        识别核心文献（耦合强度最高的文献）
        
        Args:
            top_n: 返回前N篇核心文献
            
        Returns:
            pd.DataFrame: 核心文献列表
        """
        if self.coupling_matrix is None:
            self.calculate_coupling_matrix()
        
        # 计算每篇文献的总耦合强度
        total_strengths = self.coupling_matrix.sum(axis=1).sort_values(ascending=False)
        
        # 计算每篇文献的平均耦合强度
        non_zero_counts = (self.coupling_matrix > 0).sum(axis=1)
        avg_strengths = total_strengths / np.maximum(non_zero_counts, 1)
        
        core_papers = pd.DataFrame({
            'paper_id': total_strengths.index,
            'total_coupling_strength': total_strengths.values,
            'coupling_partners': non_zero_counts[total_strengths.index].values,
            'avg_coupling_strength': avg_strengths[total_strengths.index].round(4).values
        }).head(top_n)
        
        # 添加文献详细信息
        if 'title' in self.df.columns:
            id_to_title = dict(zip(self.df['ID'].astype(str), self.df['title']))
            core_papers['title'] = core_papers['paper_id'].map(id_to_title)
        
        if 'year' in self.df.columns:
            id_to_year = dict(zip(self.df['ID'].astype(str), self.df['year']))
            core_papers['year'] = core_papers['paper_id'].map(id_to_year)
        
        if 'authors' in self.df.columns:
            id_to_authors = dict(zip(self.df['ID'].astype(str), self.df['authors']))
            core_papers['authors'] = core_papers['paper_id'].map(id_to_authors)
        
        return core_papers
    
    def find_paper_pairs(self, min_strength: int = 3, top_n: Optional[int] = None) -> pd.DataFrame:
        """
        查找高耦合强度的文献对
        
        Args:
            min_strength: 最小耦合强度
            top_n: 返回前N对（None表示返回所有）
            
        Returns:
            pd.DataFrame: 高耦合文献对
        """
        if self.coupling_strengths is None:
            self.get_coupling_strengths(min_strength=min_strength)
        
        pairs = self.coupling_strengths[self.coupling_strengths['coupling_strength'] >= min_strength]
        
        # 添加文献详细信息
        if 'title' in self.df.columns:
            id_to_title = dict(zip(self.df['ID'].astype(str), self.df['title']))
            pairs['paper1_title'] = pairs['paper1'].map(id_to_title)
            pairs['paper2_title'] = pairs['paper2'].map(id_to_title)
        
        if 'year' in self.df.columns:
            id_to_year = dict(zip(self.df['ID'].astype(str), self.df['year']))
            pairs['paper1_year'] = pairs['paper1'].map(id_to_year)
            pairs['paper2_year'] = pairs['paper2'].map(id_to_year)
        
        if top_n:
            pairs = pairs.head(top_n)
        
        return pairs
    
    def plot_coupling_heatmap(self, output_path: Optional[str] = None, 
                              max_papers: int = 50) -> None:
        """
        绘制文献耦合热力图
        
        Args:
            output_path: 输出文件路径
            max_papers: 最大显示的文献数量（选择耦合强度最高的）
        """
        if self.coupling_matrix is None:
            self.calculate_coupling_matrix()
        
        # 选择耦合强度最高的文献
        if len(self.coupling_matrix) > max_papers:
            total_strengths = self.coupling_matrix.sum(axis=1)
            top_papers = total_strengths.nlargest(max_papers).index
            plot_matrix = self.coupling_matrix.loc[top_papers, top_papers]
        else:
            plot_matrix = self.coupling_matrix
        
        fig, ax = plt.subplots(figsize=(14, 12))
        
        # 绘制热力图
        sns.heatmap(plot_matrix, cmap='YlOrRd', square=True, 
                   linewidths=0.5, cbar_kws={'label': 'Coupling Strength'},
                   ax=ax)
        
        ax.set_title('Bibliographic Coupling Heatmap', fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('Paper ID', fontsize=11)
        ax.set_ylabel('Paper ID', fontsize=11)
        
        # 旋转标签
        plt.xticks(rotation=45, ha='right', fontsize=8)
        plt.yticks(rotation=0, fontsize=8)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"热力图已保存至: {output_path}")
        else:
            plt.savefig('bibliographic_coupling_heatmap.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def plot_coupling_network(self, output_path: Optional[str] = None,
                              min_strength: int = 2, max_nodes: int = 100) -> None:
        """
        绘制文献耦合网络图
        
        Args:
            output_path: 输出文件路径
            min_strength: 最小耦合强度阈值
            max_nodes: 最大节点数
        """
        if self.coupling_strengths is None:
            self.get_coupling_strengths(min_strength=min_strength)
        
        # 检查是否有耦合数据
        if self.coupling_strengths.empty:
            print("警告: 没有文献耦合数据")
            return
        
        try:
            import networkx as nx
        except ImportError:
            print("警告: 未安装networkx库，无法绘制网络图")
            return
        
        # 筛选边
        edges_df = self.coupling_strengths[
            self.coupling_strengths['coupling_strength'] >= min_strength
        ]
        
        if len(edges_df) == 0:
            print("警告: 没有满足条件的耦合关系")
            return
        
        # 限制节点数量
        node_strengths = defaultdict(int)
        for _, row in edges_df.iterrows():
            node_strengths[row['paper1']] += row['coupling_strength']
            node_strengths[row['paper2']] += row['coupling_strength']
        
        top_nodes = sorted(node_strengths.keys(), 
                          key=lambda x: node_strengths[x], 
                          reverse=True)[:max_nodes]
        
        # 筛选边
        edges_df = edges_df[
            edges_df['paper1'].isin(top_nodes) & 
            edges_df['paper2'].isin(top_nodes)
        ]
        
        # 创建网络
        G = nx.Graph()
        
        # 添加节点
        for node in top_nodes:
            G.add_node(node, strength=node_strengths[node])
        
        # 添加边
        for _, row in edges_df.iterrows():
            G.add_edge(row['paper1'], row['paper2'], 
                      weight=row['coupling_strength'])
        
        # 使用 Visualizer 绘图
        self.visualizer.plot_network(
            G,
            output_path=output_path,
            title='Bibliographic Coupling Network',
            figsize=(16, 14),
            node_size_scale=50.0 # Match original scale
        )
    
    def plot_cluster_dendrogram(self, output_path: Optional[str] = None,
                                max_labels: int = 50) -> None:
        """
        绘制聚类树状图
        
        Args:
            output_path: 输出文件路径
            max_labels: 最大标签数量
        """
        if self.similarity_matrix is None:
            self.calculate_coupling_matrix()
        
        # 将相似度转换为距离矩阵
        distance_matrix = 1 - self.similarity_matrix.values
        np.fill_diagonal(distance_matrix, 0)
        distance_matrix = (distance_matrix + distance_matrix.T) / 2
        distance_matrix = np.maximum(distance_matrix, 0)
        
        # 层次聚类
        linkage_matrix = linkage(distance_matrix[np.triu_indices_from(distance_matrix, k=1)], 
                                 method='ward')
        
        # 选择要显示的文献（耦合强度最高的）
        if len(self.similarity_matrix) > max_labels:
            total_strengths = self.coupling_matrix.sum(axis=1)
            top_indices = total_strengths.nlargest(max_labels).index
            idx_map = {pid: i for i, pid in enumerate(self.similarity_matrix.index)}
            selected_indices = [idx_map[pid] for pid in top_indices]
            
            # 重新计算子集的距离矩阵
            sub_distance = distance_matrix[np.ix_(selected_indices, selected_indices)]
            linkage_matrix = linkage(sub_distance[np.triu_indices_from(sub_distance, k=1)], 
                                    method='ward')
            labels = [str(pid)[:20] for pid in top_indices]
        else:
            labels = [str(pid)[:20] for pid in self.similarity_matrix.index]
        
        # 绘制树状图
        fig, ax = plt.subplots(figsize=(14, 10))
        
        dendrogram(linkage_matrix, labels=labels, orientation='top',
                  leaf_rotation=90, leaf_font_size=8, ax=ax)
        
        ax.set_title('Bibliographic Coupling Cluster Dendrogram', 
                    fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('Paper ID', fontsize=11)
        ax.set_ylabel('Distance', fontsize=11)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"聚类树状图已保存至: {output_path}")
        else:
            plt.savefig('bibliographic_coupling_dendrogram.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def plot_coupling_distribution(self, output_path: Optional[str] = None) -> None:
        """
        绘制文献耦合强度分布图
        
        Args:
            output_path: 输出文件路径
        """
        if self.coupling_strengths is None:
            self.get_coupling_strengths(min_strength=1)
        
        if self.coupling_strengths.empty:
            print("警告: 没有耦合数据")
            return
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # 耦合强度分布
        strengths = self.coupling_strengths['coupling_strength']
        axes[0].hist(strengths, bins=30, color='steelblue', edgecolor='white', alpha=0.7)
        axes[0].set_xlabel('Coupling Strength', fontsize=11)
        axes[0].set_ylabel('Frequency', fontsize=11)
        axes[0].set_title('Distribution of Coupling Strength', fontsize=12, fontweight='bold')
        axes[0].axvline(strengths.mean(), color='red', linestyle='--', 
                       label=f'Mean: {strengths.mean():.2f}')
        axes[0].legend()
        
        # Salton指数分布
        salton = self.coupling_strengths['salton_index']
        axes[1].hist(salton, bins=30, color='darkorange', edgecolor='white', alpha=0.7)
        axes[1].set_xlabel('Salton Index', fontsize=11)
        axes[1].set_ylabel('Frequency', fontsize=11)
        axes[1].set_title('Distribution of Salton Index', fontsize=12, fontweight='bold')
        axes[1].axvline(salton.mean(), color='red', linestyle='--',
                       label=f'Mean: {salton.mean():.4f}')
        axes[1].legend()
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"分布图已保存至: {output_path}")
        else:
            plt.savefig('bibliographic_coupling_distribution.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """
        生成文献耦合分析摘要报告
        
        Returns:
            Dict: 摘要报告
        """
        if self.coupling_matrix is None:
            self.calculate_coupling_matrix()
        
        if self.coupling_strengths is None:
            self.get_coupling_strengths(min_strength=1)
        
        n_papers = len(self.coupling_matrix)
        
        # 基本统计
        total_coupling_pairs = len(self.coupling_strengths)
        
        if total_coupling_pairs > 0:
            avg_coupling = self.coupling_strengths['coupling_strength'].mean()
            max_coupling = self.coupling_strengths['coupling_strength'].max()
            avg_salton = self.coupling_strengths['salton_index'].mean()
            
            # 高耦合对数量
            high_coupling = len(self.coupling_strengths[
                self.coupling_strengths['coupling_strength'] >= 5
            ])
        else:
            avg_coupling = max_coupling = avg_salton = high_coupling = 0
        
        # 计算网络密度
        possible_pairs = n_papers * (n_papers - 1) / 2
        network_density = total_coupling_pairs / possible_pairs if possible_pairs > 0 else 0
        
        report = {
            'total_papers': n_papers,
            'total_coupling_pairs': total_coupling_pairs,
            'network_density': round(network_density, 4),
            'avg_coupling_strength': round(avg_coupling, 2),
            'max_coupling_strength': int(max_coupling),
            'avg_salton_index': round(avg_salton, 4),
            'high_coupling_pairs': int(high_coupling),
            'core_papers_count': min(10, n_papers)
        }
        
        return report


# 便捷函数
def analyze_bibliographic_coupling(df: pd.DataFrame, 
                                   min_strength: int = 2,
                                   n_clusters: int = 5,
                                   output_dir: Optional[str] = None) -> Dict[str, Any]:
    """
    执行完整的文献耦合分析
    
    Args:
        df: 文献数据DataFrame
        min_strength: 最小耦合强度
        n_clusters: 聚类数量
        output_dir: 输出目录
        
    Returns:
        Dict: 分析结果
    """
    analyzer = BibliographicCouplingAnalyzer(df)
    
    # 计算耦合矩阵
    analyzer.calculate_coupling_matrix()
    
    # 获取耦合强度
    coupling_strengths = analyzer.get_coupling_strengths(min_strength=min_strength)
    
    # 聚类分析
    clusters = analyzer.cluster_papers(n_clusters=n_clusters)
    cluster_summary = analyzer.get_cluster_summary()
    
    # 识别核心文献
    core_papers = analyzer.find_core_papers(top_n=10)
    
    # 高耦合文献对
    paper_pairs = analyzer.find_paper_pairs(min_strength=min_strength, top_n=20)
    
    # 生成报告
    report = analyzer.generate_summary_report()
    
    # 保存可视化
    if output_dir:
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        analyzer.plot_coupling_heatmap(
            output_path=os.path.join(output_dir, 'coupling_heatmap.png')
        )
        analyzer.plot_coupling_network(
            output_path=os.path.join(output_dir, 'coupling_network.png'),
            min_strength=min_strength
        )
        analyzer.plot_cluster_dendrogram(
            output_path=os.path.join(output_dir, 'cluster_dendrogram.png')
        )
        analyzer.plot_coupling_distribution(
            output_path=os.path.join(output_dir, 'coupling_distribution.png')
        )
    
    return {
        'report': report,
        'coupling_matrix': analyzer.coupling_matrix,
        'coupling_strengths': coupling_strengths,
        'clusters': clusters,
        'cluster_summary': cluster_summary,
        'core_papers': core_papers,
        'paper_pairs': paper_pairs
    }
