"""
引文分析模块

提供被引频次分析、高被引论文识别、引文网络构建等功能。
这是文献计量学分析的核心模块之一。
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
from typing import Dict, List, Tuple, Optional
import numpy as np
from scipy import stats

from config import get_config
from exceptions import (
    DataValidationError,
    validate_dataframe
)
from utils import truncate_string


class CitationAnalyzer:
    """
    引文分析器
    
    用于分析文献被引情况、识别高被引论文、构建引文网络等。
    
    Attributes:
        df: 包含文献数据的DataFrame
        citation_stats: 引文统计信息
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        初始化引文分析器
        
        Args:
            df: 包含文献数据的DataFrame
        """
        validate_dataframe(df, required_columns=['citations', 'ID'])
        self.df = df.copy()
        self.config = get_config()
        
        # 确保 citations 列为数值类型
        self.df['citations'] = pd.to_numeric(self.df['citations'], errors='coerce').fillna(0)
    
    def get_citation_statistics(self) -> Dict[str, float]:
        """
        获取引文统计指标
        
        Returns:
            包含各项引文统计指标的字典
        """
        citations = self.df['citations']
        
        return {
            'total_citations': int(citations.sum()),
            'average_citations': round(citations.mean(), 2),
            'median_citations': int(citations.median()),
            'max_citations': int(citations.max()),
            'min_citations': int(citations.min()),
            'std_citations': round(citations.std(), 2),
            'papers_with_citations': int((citations > 0).sum()),
            'papers_without_citations': int((citations == 0).sum()),
            'citation_rate': round((citations > 0).mean() * 100, 2)
        }
    
    def get_highly_cited_papers(self, top_n: int = 20, 
                                 threshold: Optional[int] = None) -> pd.DataFrame:
        """
        获取高被引论文
        
        Args:
            top_n: 返回前N篇高被引论文
            threshold: 被引频次阈值（若指定则忽略top_n）
        
        Returns:
            高被引论文DataFrame
        """
        if threshold is not None:
            highly_cited = self.df[self.df['citations'] >= threshold].copy()
        else:
            highly_cited = self.df.nlargest(top_n, 'citations').copy()
        
        # 选择关键列
        columns = ['ID', 'title', 'author', 'year', 'journal', 'citations']
        available_columns = [col for col in columns if col in highly_cited.columns]
        
        return highly_cited[available_columns].sort_values('citations', ascending=False)
    
    def get_citation_distribution(self, bins: Optional[List[int]] = None) -> pd.DataFrame:
        """
        获取引文分布统计
        
        Args:
            bins: 分箱边界（默认为 [0, 1, 5, 10, 20, 50, 100, float('inf')]）
        
        Returns:
            引文分布统计DataFrame
        """
        if bins is None:
            bins = [0, 1, 5, 10, 20, 50, 100, float('inf')]
        
        labels = ['0', '1-4', '5-9', '10-19', '20-49', '50-99', '100+']
        
        self.df['citation_bin'] = pd.cut(
            self.df['citations'], 
            bins=bins, 
            labels=labels[:len(bins)-1],
            right=False
        )
        
        distribution = self.df['citation_bin'].value_counts().sort_index()
        
        result = pd.DataFrame({
            'citation_range': distribution.index,
            'paper_count': distribution.values,
            'percentage': [round(p, 2) for p in distribution.values / len(self.df) * 100]
        })
        
        return result
    
    def calculate_h_index(self, author: Optional[str] = None) -> int:
        """
        计算 H-index
        
        Args:
            author: 作者名称（若为None则计算整个数据集的H-index）
        
        Returns:
            H-index 值
        """
        if author:
            # 筛选该作者的论文
            author_papers = self.df[
                self.df['authors_list'].apply(lambda x: author in x if isinstance(x, list) else False)
            ]
            citations = author_papers['citations'].sort_values(ascending=False).values
        else:
            citations = self.df['citations'].sort_values(ascending=False).values
        
        h_index = 0
        for i, c in enumerate(citations):
            if c >= i + 1:
                h_index = i + 1
            else:
                break
        
        return h_index
    
    def calculate_g_index(self) -> int:
        """
        计算 G-index
        
        G-index 是对 H-index 的改进，考虑了高被引论文的额外贡献。
        
        Returns:
            G-index 值
        """
        citations = self.df['citations'].sort_values(ascending=False).values
        
        g_index = 0
        cumulative_citations = 0
        
        for i, c in enumerate(citations):
            cumulative_citations += c
            if cumulative_citations >= (i + 1) ** 2:
                g_index = i + 1
            else:
                break
        
        return g_index
    
    def identify_citation_outliers(self, method: str = 'iqr') -> pd.DataFrame:
        """
        识别引文异常值（高被引异常论文）
        
        Args:
            method: 异常值检测方法 ('iqr' 或 'zscore')
        
        Returns:
            异常值论文DataFrame
        """
        citations = self.df['citations']
        
        if method == 'iqr':
            Q1 = citations.quantile(0.25)
            Q3 = citations.quantile(0.75)
            IQR = Q3 - Q1
            upper_bound = Q3 + 1.5 * IQR
            outliers = self.df[citations > upper_bound].copy()
        elif method == 'zscore':
            z_scores = np.abs(stats.zscore(citations))
            outliers = self.df[z_scores > 3].copy()
        else:
            raise ValueError(f"Unknown method: {method}")
        
        return outliers.sort_values('citations', ascending=False)
    
    def plot_citation_distribution(self, output_path: Optional[str] = None,
                                    figsize: Tuple[int, int] = (12, 6)) -> None:
        """
        绘制引文分布图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
        
        # 左图：引文分布直方图
        citations = self.df[self.df['citations'] > 0]['citations']
        ax1.hist(citations, bins=50, color='steelblue', edgecolor='navy', alpha=0.7)
        ax1.set_xlabel('被引频次', fontsize=self.config.visualization.label_fontsize)
        ax1.set_ylabel('论文数量', fontsize=self.config.visualization.label_fontsize)
        ax1.set_title('被引频次分布', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        ax1.grid(axis='y', alpha=0.3)
        
        # 添加统计信息
        stats_text = (
            f"Mean: {citations.mean():.1f}\n"
            f"Median: {citations.median():.1f}\n"
            f"Max: {citations.max()}"
        )
        ax1.text(0.95, 0.95, stats_text, transform=ax1.transAxes,
                verticalalignment='top', horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # 右图：引文分箱柱状图
        dist_df = self.get_citation_distribution()
        bars = ax2.bar(range(len(dist_df)), dist_df['paper_count'], 
                       color=plt.cm.viridis(np.linspace(0, 0.8, len(dist_df))),
                       edgecolor='navy')
        ax2.set_xticks(range(len(dist_df)))
        ax2.set_xticklabels(dist_df['citation_range'], rotation=45)
        ax2.set_xlabel('被引频次区间', fontsize=self.config.visualization.label_fontsize)
        ax2.set_ylabel('论文数量', fontsize=self.config.visualization.label_fontsize)
        ax2.set_title('引文分布区间统计', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        ax2.grid(axis='y', alpha=0.3)
        
        # 添加数值标签
        for bar, count in zip(bars, dist_df['paper_count']):
            if count > 0:
                ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                        str(count), ha='center', va='bottom', fontsize=8)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, 
                       dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def plot_top_cited_papers(self, output_path: Optional[str] = None,
                               figsize: Tuple[int, int] = (12, 10),
                               top_n: int = 20) -> None:
        """
        绘制高被引论文图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示前N篇论文
        """
        top_papers = self.get_highly_cited_papers(top_n=top_n)
        
        plt.figure(figsize=figsize)
        
        # 截断过长的标题
        labels = [
            f"{i+1}. {truncate_string(title, max_length=50)}"
            for i, title in enumerate(top_papers['title'])
        ]
        
        colors = plt.cm.Reds(np.linspace(0.4, 0.9, len(top_papers)))
        
        bars = plt.barh(range(len(top_papers)), top_papers['citations'],
                        color=colors, edgecolor='darkred')
        
        plt.yticks(range(len(top_papers)), labels, fontsize=9)
        plt.xlabel('被引频次', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('论文', fontsize=self.config.visualization.label_fontsize)
        plt.title(f'Top {top_n} 高被引论文', 
                 fontsize=self.config.visualization.title_fontsize, 
                 fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        
        # 添加数值标签
        for i, (bar, count) in enumerate(zip(bars, top_papers['citations'])):
            plt.text(count + max(top_papers['citations']) * 0.01, i, 
                    str(count), va='center', fontsize=9, fontweight='bold')
        
        plt.gca().invert_yaxis()  # 最高被引在顶部
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, 
                       dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def plot_citation_trend_by_year(self, output_path: Optional[str] = None,
                                     figsize: Tuple[int, int] = (12, 6)) -> None:
        """
        绘制年度平均被引趋势图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        if 'year' not in self.df.columns:
            print("数据中缺少年份信息")
            return
        
        yearly_stats = self.df.groupby('year').agg({
            'citations': ['mean', 'median', 'sum', 'count']
        }).reset_index()
        
        yearly_stats.columns = ['year', 'mean_citations', 'median_citations', 
                                'total_citations', 'paper_count']
        
        # 只显示近20年数据
        recent_years = yearly_stats[yearly_stats['year'] >= yearly_stats['year'].max() - 20]
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
        
        # 左图：年度平均被引
        ax1.plot(recent_years['year'], recent_years['mean_citations'],
                marker='o', linewidth=2, markersize=6, color='steelblue', label='平均被引')
        ax1.plot(recent_years['year'], recent_years['median_citations'],
                marker='s', linewidth=2, markersize=6, color='orange', 
                linestyle='--', label='中位数被引')
        ax1.set_xlabel('年份', fontsize=self.config.visualization.label_fontsize)
        ax1.set_ylabel('被引频次', fontsize=self.config.visualization.label_fontsize)
        ax1.set_title('年度平均被引趋势', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        ax1.legend()
        ax1.grid(alpha=0.3)
        
        # 右图：年度总被引
        ax2.bar(recent_years['year'], recent_years['total_citations'],
                color='darkgreen', alpha=0.7, edgecolor='darkgreen')
        ax2.set_xlabel('年份', fontsize=self.config.visualization.label_fontsize)
        ax2.set_ylabel('总被引频次', fontsize=self.config.visualization.label_fontsize)
        ax2.set_title('年度总被引趋势', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        ax2.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, 
                       dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def print_report(self, top_n: int = 20) -> None:
        """
        打印引文分析报告
        
        Args:
            top_n: 显示前N篇高被引论文
        """
        print("="*60)
        print("引文分析报告")
        print("="*60)
        
        # 基本统计
        stats = self.get_citation_statistics()
        print("\n引文统计指标:")
        for key, value in stats.items():
            print(f"  {key}: {value}")
        
        # H-index 和 G-index
        print(f"\n数据集 H-index: {self.calculate_h_index()}")
        print(f"数据集 G-index: {self.calculate_g_index()}")
        
        # 高被引论文
        print(f"\nTop {top_n} 高被引论文:")
        high_cited = self.get_highly_cited_papers(top_n=top_n)
        print(high_cited.to_string(index=False))
        
        # 引文分布
        print("\n引文分布:")
        dist = self.get_citation_distribution()
        print(dist.to_string(index=False))


if __name__ == "__main__":
    from data_loader import BibDataLoader
    from config import configure_analysis
    
    # 初始化配置
    configure_analysis()
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = CitationAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_citation_distribution("refs/plots/citation_distribution.png")
    analyzer.plot_top_cited_papers("refs/plots/top_cited_papers.png")
    analyzer.plot_citation_trend_by_year("refs/plots/citation_trend_by_year.png")
