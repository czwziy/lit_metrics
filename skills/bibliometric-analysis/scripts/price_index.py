"""
Price指数分析模块

提供文献老化分析和Price指数计算功能。
Price指数是衡量文献半衰期和知识更新速度的重要指标。

Reference:
    Price, D. J. D. (1963). Little Science, Big Science.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

from config import get_config
from exceptions import validate_dataframe


class PriceIndexAnalyzer:
    """
    Price指数分析器
    
    用于计算文献的Price指数、半衰期、引用老化等指标。
    
    Attributes:
        df: 包含文献数据的DataFrame
        reference_year: 参考年份（默认为当前年份）
    """
    
    def __init__(self, df: pd.DataFrame, reference_year: Optional[int] = None):
        """
        初始化Price指数分析器
        
        Args:
            df: 包含文献数据的DataFrame，必须包含 'year' 列
            reference_year: 参考年份（默认为当前年份）
        """
        validate_dataframe(df, required_columns=['year'])
        self.df = df.copy()
        self.config = get_config()
        self.reference_year = reference_year or pd.Timestamp.now().year
        
        # 确保年份列为数值类型
        self.df['year'] = pd.to_numeric(self.df['year'], errors='coerce')
        self.df = self.df.dropna(subset=['year'])
        self.df['year'] = self.df['year'].astype(int)
    
    def calculate_price_index(self, years_back: int = 5) -> Dict[str, float]:
        """
        计算Price指数
        
        Price指数 = 近N年文献被引量 / 总被引量
        反映研究的前沿性和知识更新速度。
        
        根据Price的定义，Price指数衡量的是文献引用中近期文献所占的比例。
        一般认为Price指数约0.5，即近期文献（近5年）占引用的一半。
        
        Args:
            years_back: 回溯年数（默认5年）
        
        Returns:
            包含Price指数和相关指标的字典
        """
        recent_cutoff = self.reference_year - years_back
        
        # 计算基于发文量的Price指数
        total_papers = len(self.df)
        recent_papers = len(self.df[self.df['year'] >= recent_cutoff])
        older_papers = total_papers - recent_papers
        
        price_index_papers = recent_papers / total_papers if total_papers > 0 else 0
        
        # 如果存在被引数据，计算基于被引的Price指数（更准确）
        price_index_citations = None
        if 'citations' in self.df.columns:
            total_citations = self.df['citations'].sum()
            recent_citations = self.df[self.df['year'] >= recent_cutoff]['citations'].sum()
            if total_citations > 0:
                price_index_citations = recent_citations / total_citations
        
        # 使用更准确的指标
        price_index = price_index_citations if price_index_citations is not None else price_index_papers
        
        return {
            'price_index': round(price_index, 4),
            'price_index_papers': round(price_index_papers, 4),
            'price_index_citations': round(price_index_citations, 4) if price_index_citations is not None else None,
            'recent_papers': recent_papers,
            'older_papers': older_papers,
            'total_papers': total_papers,
            'years_back': years_back,
            'recent_cutoff_year': recent_cutoff,
            'interpretation': self._interpret_price_index(price_index)
        }
    
    def _interpret_price_index(self, price_index: float) -> str:
        """
        解释Price指数的含义
        
        Args:
            price_index: Price指数值
        
        Returns:
            解释文本
        """
        if price_index >= 0.7:
            return "研究前沿性极高，知识更新速度非常快"
        elif price_index >= 0.5:
            return "研究前沿性较高，知识更新速度较快"
        elif price_index >= 0.3:
            return "研究处于稳定发展期，知识更新速度适中"
        else:
            return "研究相对成熟，知识更新速度较慢"
    
    def calculate_half_life(self, citation_column: Optional[str] = 'citations') -> Dict[str, any]:
        """
        计算文献半衰期
        
        半衰期是指文献引用量下降到峰值一半所需的时间。
        
        Args:
            citation_column: 被引频次列名（如果有）
        
        Returns:
            包含半衰期信息的字典
        """
        # 按年份统计发文量
        yearly_counts = self.df.groupby('year').size().sort_index()
        
        if len(yearly_counts) == 0:
            return {'half_life': None, 'message': '数据不足'}
        
        peak_year = yearly_counts.idxmax()
        peak_count = yearly_counts.max()
        half_count = peak_count / 2
        
        # 寻找半衰期（从峰值年份向后找）
        years_after_peak = yearly_counts[yearly_counts.index >= peak_year]
        half_life_year = None
        
        for year, count in years_after_peak.items():
            if count <= half_count:
                half_life_year = year
                break
        
        if half_life_year:
            half_life = half_life_year - peak_year
        else:
            half_life = self.reference_year - peak_year
        
        return {
            'half_life_years': half_life,
            'peak_year': int(peak_year),
            'peak_count': int(peak_count),
            'half_count': half_count,
            'total_span_years': int(self.df['year'].max() - self.df['year'].min()),
            'interpretation': f"该领域文献半衰期约为 {half_life} 年"
        }
    
    def calculate_citation_age_distribution(self) -> pd.DataFrame:
        """
        计算引用年龄分布
        
        分析不同年龄段文献的分布情况。
        
        Returns:
            年龄分布DataFrame
        """
        self.df['age'] = self.reference_year - self.df['year']
        
        # 定义年龄段
        bins = [0, 2, 5, 10, 20, float('inf')]
        labels = ['0-2年', '3-5年', '6-10年', '11-20年', '20年以上']
        
        self.df['age_group'] = pd.cut(self.df['age'], bins=bins, labels=labels, right=True)
        
        age_dist = self.df['age_group'].value_counts().sort_index().reset_index()
        age_dist.columns = ['age_group', 'count']
        age_dist['percentage'] = (age_dist['count'] / age_dist['count'].sum() * 100).round(2)
        
        return age_dist
    
    def calculate_obsolescence_rate(self) -> Dict[str, float]:
        """
        计算文献老化率
        
        分析文献随时间的老化速度。
        
        Returns:
            老化率指标字典
        """
        yearly_counts = self.df.groupby('year').size().sort_index()
        
        if len(yearly_counts) < 3:
            return {'obsolescence_rate': None, 'message': '数据不足'}
        
        # 计算年均变化率
        recent_5yr = yearly_counts.tail(5).mean() if len(yearly_counts) >= 5 else yearly_counts.mean()
        previous_5yr = yearly_counts.tail(10).head(5).mean() if len(yearly_counts) >= 10 else yearly_counts.head(5).mean()
        
        if previous_5yr > 0:
            change_rate = (recent_5yr - previous_5yr) / previous_5yr
        else:
            change_rate = 0.0 if recent_5yr == 0 else float('inf')
        
        return {
            'obsolescence_rate': round(change_rate, 4),
            'recent_5yr_avg': round(recent_5yr, 2),
            'previous_5yr_avg': round(previous_5yr, 2),
            'trend': '上升' if change_rate > 0.1 else ('下降' if change_rate < -0.1 else '稳定')
        }
    
    def plot_price_index_timeline(self, output_path: Optional[str] = None,
                                   figsize: Tuple[int, int] = (12, 6),
                                   window_size: int = 5) -> None:
        """
        绘制Price指数时间线
        
        展示Price指数随时间的变化趋势。
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            window_size: 滑动窗口大小
        """
        years = sorted(self.df['year'].unique())
        
        if len(years) < window_size + 1:
            print("数据年份不足，无法绘制Price指数时间线")
            return
        
        price_indices = []
        valid_years = []
        
        for i in range(window_size, len(years)):
            window_years = years[i-window_size:i]
            window_df = self.df[self.df['year'].isin(window_years)]
            
            if len(window_df) > 0:
                recent_df = window_df[window_df['year'] >= years[i-2]]  # 近2年
                price_idx = len(recent_df) / len(window_df)
                price_indices.append(price_idx)
                valid_years.append(years[i])
        
        if not price_indices:
            print("无法计算Price指数")
            return
        
        plt.figure(figsize=figsize)
        
        plt.plot(valid_years, price_indices, marker='o', linewidth=2, 
                markersize=6, color='steelblue', label=f'{window_size}年窗口Price指数')
        plt.axhline(y=0.5, color='red', linestyle='--', alpha=0.5, label='Price指数=0.5')
        plt.axhline(y=0.7, color='green', linestyle='--', alpha=0.5, label='Price指数=0.7')
        
        plt.xlabel('年份', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('Price指数', fontsize=self.config.visualization.label_fontsize)
        plt.title('Price指数时间变化趋势', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.legend()
        plt.grid(alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def plot_citation_age_distribution(self, output_path: Optional[str] = None,
                                        figsize: Tuple[int, int] = (10, 6)) -> None:
        """
        绘制引用年龄分布图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        age_dist = self.calculate_citation_age_distribution()
        
        plt.figure(figsize=figsize)
        
        colors = plt.cm.viridis(np.linspace(0, 0.8, len(age_dist)))
        bars = plt.bar(age_dist['age_group'], age_dist['count'], color=colors, edgecolor='navy')
        
        plt.xlabel('文献年龄', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('文献数量', fontsize=self.config.visualization.label_fontsize)
        plt.title('文献年龄分布', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.grid(axis='y', alpha=0.3)
        
        # 添加百分比标签
        for bar, pct in zip(bars, age_dist['percentage']):
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2., height,
                    f'{pct}%', ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def print_report(self) -> None:
        """
        打印Price指数分析报告
        """
        print("="*60)
        print("Price指数与文献老化分析报告")
        print("="*60)
        
        # Price指数
        print("\n【Price指数分析】")
        for years in [3, 5, 10]:
            price_info = self.calculate_price_index(years_back=years)
            print(f"\n近{years}年Price指数:")
            print(f"  Price指数: {price_info['price_index']:.4f}")
            print(f"  近{years}年文献: {price_info['recent_papers']} 篇")
            print(f"  解释: {price_info['interpretation']}")
        
        # 半衰期
        print("\n【文献半衰期分析】")
        half_life_info = self.calculate_half_life()
        if half_life_info.get('half_life_years'):
            print(f"  半衰期: {half_life_info['half_life_years']} 年")
            print(f"  峰值年份: {half_life_info['peak_year']}")
            print(f"  峰值发文量: {half_life_info['peak_count']} 篇")
            print(f"  {half_life_info['interpretation']}")
        
        # 老化率
        print("\n【文献老化率分析】")
        obs_info = self.calculate_obsolescence_rate()
        if obs_info.get('obsolescence_rate') is not None:
            print(f"  老化率: {obs_info['obsolescence_rate']:.4f}")
            print(f"  近5年均发文: {obs_info['recent_5yr_avg']} 篇")
            print(f"  前5年均发文: {obs_info['previous_5yr_avg']} 篇")
            print(f"  趋势: {obs_info['trend']}")
        
        # 年龄分布
        print("\n【文献年龄分布】")
        age_dist = self.calculate_citation_age_distribution()
        print(age_dist.to_string(index=False))


def calculate_price_index_for_journals(df: pd.DataFrame, 
                                        journal_column: str = 'journal',
                                        year_column: str = 'year',
                                        top_n: int = 10) -> pd.DataFrame:
    """
    计算各期刊的Price指数
    
    Args:
        df: 文献数据
        journal_column: 期刊列名
        year_column: 年份列名
        top_n: 返回前N个期刊
    
    Returns:
        期刊Price指数DataFrame
    """
    reference_year = pd.Timestamp.now().year
    recent_cutoff = reference_year - 5
    
    journal_stats = []
    
    for journal, group in df.groupby(journal_column):
        total = len(group)
        recent = len(group[group[year_column] >= recent_cutoff])
        price_idx = recent / total if total > 0 else 0
        
        journal_stats.append({
            'journal': journal,
            'total_papers': total,
            'recent_papers': recent,
            'price_index': round(price_idx, 4)
        })
    
    result_df = pd.DataFrame(journal_stats)
    result_df = result_df.sort_values('price_index', ascending=False).head(top_n)
    
    return result_df


if __name__ == "__main__":
    from data_loader import BibDataLoader
    from config import configure_analysis
    
    configure_analysis()
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = PriceIndexAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_price_index_timeline("refs/plots/price_index_timeline.png")
    analyzer.plot_citation_age_distribution("refs/plots/citation_age_distribution.png")
