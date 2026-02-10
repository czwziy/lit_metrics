import pandas as pd
import matplotlib.pyplot as plt
from typing import Dict, List, Optional, Tuple, Any
import numpy as np

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


class PublicationTrendAnalyzer:
    """发文趋势分析器"""
    
    def __init__(self, df: pd.DataFrame) -> None:
        """
        初始化发文趋势分析器
        
        Args:
            df: 包含文献数据的DataFrame
        """
        self.df: pd.DataFrame = df
        self.yearly_counts: Optional[pd.DataFrame] = None
        self.cumulative_counts: Optional[pd.DataFrame] = None

    def analyze_yearly_publications(self) -> pd.DataFrame:
        """
        分析年度发文量
        
        Returns:
            年度发文量统计DataFrame
        """
        yearly = self.df.groupby('year').size().reset_index(name='count')
        yearly = yearly.sort_values('year')
        yearly['cumulative'] = yearly['count'].cumsum()
        
        self.yearly_counts = yearly
        self.cumulative_counts = yearly[['year', 'cumulative']]
        
        return yearly
    
    def get_growth_rate(self) -> pd.DataFrame:
        """
        计算年度增长率
        
        Returns:
            包含增长率和移动平均的DataFrame
        """
        if self.yearly_counts is None:
            self.analyze_yearly_publications()
        
        yearly = self.yearly_counts.copy()
        yearly['growth_rate'] = yearly['count'].pct_change() * 100
        yearly['moving_avg'] = yearly['count'].rolling(window=3, min_periods=1).mean()
        
        return yearly
    
    def plot_yearly_publications(self, output_path: Optional[str] = None, 
                                 figsize: Tuple[int, int] = (12, 6),
                                 start_year: Optional[int] = None,
                                 end_year: Optional[int] = None) -> None:
        """
        绘制年度发文量图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            start_year: 起始年份（包含），None表示从最早年份开始
            end_year: 结束年份（包含），None表示到最晚年份结束
        """
        if self.yearly_counts is None:
            self.analyze_yearly_publications()
        
        plot_df = self.yearly_counts.copy()
        
        if start_year is not None:
            plot_df = plot_df[plot_df['year'] >= start_year]
        if end_year is not None:
            plot_df = plot_df[plot_df['year'] <= end_year]
        
        if plot_df.empty:
            print(f"警告：年份范围 [{start_year}, {end_year}] 内没有数据")
            return
        
        plot_df = plot_df.reset_index(drop=True)
        plot_df['cumulative'] = plot_df['count'].cumsum()
        
        plt.figure(figsize=figsize)
        
        plt.subplot(1, 2, 1)
        bars = plt.bar(plot_df['year'], plot_df['count'], 
                      color='steelblue', edgecolor='navy')
        plt.xlabel('年份', fontsize=12)
        plt.ylabel('发文量', fontsize=12)
        plt.title('年度发文量分布', fontsize=14, fontweight='bold')
        plt.xticks(rotation=45)
        plt.grid(axis='y', alpha=0.3)
        
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                plt.text(bar.get_x() + bar.get_width()/2., height,
                        f'{int(height)}',
                        ha='center', va='bottom', fontsize=8)
        
        plt.subplot(1, 2, 2)
        plt.plot(plot_df['year'], plot_df['cumulative'], 
                marker='o', linewidth=2, markersize=6, color='darkorange')
        plt.fill_between(plot_df['year'], plot_df['cumulative'], 
                        alpha=0.3, color='darkorange')
        plt.xlabel('年份', fontsize=12)
        plt.ylabel('累计发文量', fontsize=12)
        plt.title('累计发文量趋势', fontsize=14, fontweight='bold')
        plt.xticks(rotation=45)
        plt.grid(alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
            plt.close()

    
    def plot_growth_rate(self, output_path: Optional[str] = None, 
                         figsize: Tuple[int, int] = (12, 5)) -> None:
        """
        绘制增长率趋势图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        growth_df = self.get_growth_rate()
        
        plt.figure(figsize=figsize)
        
        plt.plot(growth_df['year'], growth_df['growth_rate'], 
                marker='s', linewidth=2, markersize=5, color='crimson', label='年增长率')
        plt.plot(growth_df['year'], growth_df['moving_avg'], 
                linewidth=2, color='blue', linestyle='--', label='3年移动平均')
        
        plt.axhline(y=0, color='gray', linestyle='-', linewidth=0.5)
        plt.xlabel('年份', fontsize=12)
        plt.ylabel('增长率 (%)', fontsize=12)
        plt.title('发文量年增长率趋势', fontsize=14, fontweight='bold')
        plt.xticks(rotation=45)
        plt.legend(fontsize=10)
        plt.grid(alpha=0.3)
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
            plt.close()

    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取发文趋势统计信息
        
        Returns:
            统计信息字典
        """
        if self.yearly_counts is None:
            self.analyze_yearly_publications()
        
        stats: Dict[str, Any] = {
            '研究起始年': int(self.yearly_counts['year'].min()),
            '研究结束年': int(self.yearly_counts['year'].max()),
            '研究时长（年）': int(self.yearly_counts['year'].max() - self.yearly_counts['year'].min()),
            '总发文量': int(self.yearly_counts['count'].sum()),
            '年均发文量': round(self.yearly_counts['count'].mean(), 2),
            '最高年发文量': int(self.yearly_counts['count'].max()),
            '最高年份': int(self.yearly_counts.loc[self.yearly_counts['count'].idxmax(), 'year']),
            '最低年发文量': int(self.yearly_counts['count'].min()),
            '最低年份': int(self.yearly_counts.loc[self.yearly_counts['count'].idxmin(), 'year']),
        }
        return stats
    
    def print_report(self) -> None:
        """
        打印发文趋势分析报告
        """
        if self.yearly_counts is None:
            self.analyze_yearly_publications()
        
        stats = self.get_statistics()
        
        print("="*60)
        print("发文趋势分析报告")
        print("="*60)
        
        for key, value in stats.items():
            print(f"{key:15s}: {value}")
        
        print("\n" + "="*60)
        print("年度发文量详情")
        print("="*60)
        print(self.yearly_counts.to_string(index=False))


if __name__ == "__main__":
    from data_loader import BibDataLoader
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = PublicationTrendAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_yearly_publications("refs/plots/publication_trend.png")
    analyzer.plot_growth_rate("refs/plots/growth_rate.png")
