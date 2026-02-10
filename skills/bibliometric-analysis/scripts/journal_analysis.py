import pandas as pd
import matplotlib.pyplot as plt
from collections import Counter
from typing import Dict, List, Optional, Tuple, Any
import numpy as np


class JournalAnalyzer:
    """期刊分析器"""
    
    def __init__(self, df: pd.DataFrame) -> None:
        """
        初始化期刊分析器
        
        Args:
            df: 包含文献数据的DataFrame
        """
        self.df: pd.DataFrame = df
        self.journal_stats: Optional[pd.DataFrame] = None
        
    def analyze_journals(self, top_n: int = 20) -> pd.DataFrame:
        """
        分析期刊发文量
        
        Args:
            top_n: 返回前N个期刊
            
        Returns:
            期刊统计DataFrame
        """
        journal_counts = self.df.groupby('journal').agg({
            'ID': 'count'
        }).reset_index()
        
        journal_counts.columns = ['journal', 'article_count']
        
        self.journal_stats = journal_counts.sort_values('article_count', ascending=False).reset_index(drop=True)
        
        return self.journal_stats.head(top_n)
    
    def plot_top_journals(self, output_path: Optional[str] = None, 
                          figsize: Tuple[int, int] = (10, 8), 
                          top_n: int = 15) -> None:
        """
        绘制Top期刊发文量图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示前N个期刊
        """
        if self.journal_stats is None:
            self.analyze_journals(top_n)
        
        top_journals = self.journal_stats.head(top_n).copy()
        top_journals['short_name'] = top_journals['journal'].str[:40] + '...'
        
        fig, ax = plt.subplots(figsize=figsize)
        
        bars = ax.barh(range(len(top_journals)), top_journals['article_count'],
                       color='steelblue', edgecolor='navy')
        ax.set_yticks(range(len(top_journals)))
        ax.set_yticklabels(top_journals['short_name'], fontsize=9)
        ax.set_xlabel('发文量', fontsize=12)
        ax.set_ylabel('期刊', fontsize=12)
        ax.set_title(f'Top {top_n} 期刊发文量', fontsize=14, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        
        for i, (bar, count) in enumerate(zip(bars, top_journals['article_count'])):
            ax.text(count + 0.1, i, str(count), 
                    va='center', fontsize=9, fontweight='bold')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
            plt.close()
    
    def plot_journal_distribution(self, output_path: Optional[str] = None, 
                                  figsize: Tuple[int, int] = (10, 6)) -> None:
        """
        绘制期刊发文量分布饼图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        if self.journal_stats is None:
            self.analyze_journals()
        
        top_10 = self.journal_stats.head(10)
        others = self.journal_stats.iloc[10:]['article_count'].sum()
        
        if others > 0:
            plot_data = list(top_10['article_count']) + [others]
            labels = [f"{name[:30]} ({count})" for name, count in zip(top_10['journal'], top_10['article_count'])] + [f'其他 ({others})']
        else:
            plot_data = list(top_10['article_count'])
            labels = [f"{name[:30]} ({count})" for name, count in zip(top_10['journal'], top_10['article_count'])]
        
        plt.figure(figsize=figsize)
        
        colors = plt.cm.Set3(range(len(plot_data)))
        wedges, texts, autotexts = plt.pie(plot_data, labels=labels, autopct='%1.1f%%',
                                            colors=colors, startangle=90)
        
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
            autotext.set_fontsize(9)
        
        plt.title('期刊发文量分布', fontsize=14, fontweight='bold')
        plt.axis('equal')
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def calculate_bradford_law(self, zones: int = 3) -> List[Dict[str, Any]]:
        """
        计算布拉德福定律分区
        
        布拉德福定律：将期刊按发文量降序排列，分为三个区，
        每个区的发文量大致相等。
        
        Args:
            zones: 分区数量（默认为3）
            
        Returns:
            分区信息列表
        """
        if self.journal_stats is None:
            self.analyze_journals()
        
        total_journals = len(self.journal_stats)
        total_articles = self.journal_stats['article_count'].sum()
        articles_per_zone = total_articles / zones
        
        zone_info: List[Dict[str, Any]] = []
        current_zone = 1
        zone_articles = 0
        zone_journals: List[str] = []
        
        for idx, row in self.journal_stats.iterrows():
            zone_articles += row['article_count']
            zone_journals.append(row['journal'])
            
            if zone_articles >= articles_per_zone or idx == len(self.journal_stats) - 1:
                zone_info.append({
                    'zone': current_zone,
                    'journal_count': len(zone_journals),
                    'article_count': zone_articles,
                    'journals': zone_journals[:5] + ['...'] if len(zone_journals) > 5 else zone_journals
                })
                current_zone += 1
                zone_articles = 0
                zone_journals = []
            
            if current_zone > zones:
                break
        
        return zone_info
    
    def print_report(self, top_n: int = 20) -> None:
        """
        打印期刊分析报告
        
        Args:
            top_n: 显示前N个期刊
        """
        print("="*60)
        print("期刊分析报告")
        print("="*60)
        
        stats = self.analyze_journals(top_n)
        print(f"\nTop {top_n} 期刊发文量:")
        print(stats[['journal', 'article_count']].to_string(index=False))
        
        print(f"\n总体统计:")
        print(f"  期刊总数: {len(self.journal_stats)}")
        print(f"  平均每期刊发文量: {self.journal_stats['article_count'].mean():.2f}")
        print(f"  最高发文量期刊: {self.journal_stats.iloc[0]['journal']} ({self.journal_stats.iloc[0]['article_count']}篇)")
        
        bradford = self.calculate_bradford_law()
        print(f"\n布拉德福分区分析:")
        for zone in bradford:
            print(f"  分区{zone['zone']}: {zone['journal_count']}个期刊, {zone['article_count']}篇文章")


if __name__ == "__main__":
    from data_loader import BibDataLoader
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = JournalAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_top_journals("refs/plots/top_journals.png", top_n=15)
    analyzer.plot_journal_distribution("refs/plots/journal_distribution.png")
