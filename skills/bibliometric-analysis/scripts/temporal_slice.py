"""
时间切片分析模块 (Temporal Slice Analysis)

提供文献计量学的时间维度分析功能，包括时间切片、主题演化、趋势追踪等。
这是文献计量学中分析研究前沿和主题演化的核心方法。

Reference:
    Chen, C. (2006). CiteSpace II: Detecting and visualizing emerging trends and transient patterns in scientific literature.
    Journal of the American Society for Information Science and Technology, 57(3), 359-377.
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


class TemporalSliceAnalyzer:
    """
    时间切片分析器

    用于分析文献数据的时间演化模式，识别研究主题的兴起、发展和衰退。

    Attributes:
        df: 包含文献数据的DataFrame
        time_slices: 时间切片列表
        slice_results: 各时间切片的分析结果
    """

    def __init__(self, df: pd.DataFrame, thesaurus: Optional[Dict[str, str]] = None):
        """
        初始化时间切片分析器

        Args:
            df: 包含文献数据的DataFrame，必须包含 'year' 列
            thesaurus: 同义词表字典，用于清洗关键词
        """
        validate_dataframe(df, required_columns=['year'])
        self.df = df.copy()
        self.thesaurus = thesaurus or {}
        self.config = get_config()
        self.time_slices: List[Tuple[int, int]] = []
        self.slice_results: Dict[Tuple[int, int], Dict] = {}

        # 确保年份列为数值类型
        self.df['year'] = pd.to_numeric(self.df['year'], errors='coerce')
        self.df = self.df.dropna(subset=['year'])
        self.df['year'] = self.df['year'].astype(int)

    def create_time_slices(self, slice_type: str = 'equal',
                          n_slices: int = 5,
                          slice_size: Optional[int] = None) -> List[Tuple[int, int]]:
        """
        创建时间切片

        Args:
            slice_type: 切片类型 ('equal' 等分, 'year' 按年, 'cumulative' 累积)
            n_slices: 切片数量（用于 equal 类型）
            slice_size: 切片大小年数（用于 year 类型）

        Returns:
            时间切片列表，每个元素为 (start_year, end_year)
        """
        min_year = int(self.df['year'].min())
        max_year = int(self.df['year'].max())
        total_years = max_year - min_year + 1

        if slice_type == 'equal':
            # 等分时间切片
            years_per_slice = max(1, total_years // n_slices)
            slices = []
            for i in range(n_slices):
                start = min_year + i * years_per_slice
                end = min(start + years_per_slice - 1, max_year)
                if i == n_slices - 1:  # 最后一个切片包含剩余年份
                    end = max_year
                slices.append((start, end))
            self.time_slices = slices

        elif slice_type == 'year':
            # 按固定年数切片
            slice_size = slice_size or max(1, total_years // 5)
            slices = []
            start = min_year
            while start <= max_year:
                end = min(start + slice_size - 1, max_year)
                slices.append((start, end))
                start = end + 1
            self.time_slices = slices

        elif slice_type == 'cumulative':
            # 累积切片（从起始年到各时间点）
            years = sorted(self.df['year'].unique())
            step = max(1, len(years) // n_slices)
            slices = []
            for i in range(step, len(years) + 1, step):
                end_year = years[min(i - 1, len(years) - 1)]
                slices.append((min_year, end_year))
            self.time_slices = slices

        return self.time_slices

    def _normalize_keywords(self, keywords: List[str]) -> List[str]:
        """ Helper to apply thesaurus mapping and filtering """
        if not keywords: return []
        
        normalized = []
        import re
        clean_pattern = re.compile(r'[\"\'“”‘’《》]')
        
        for k in keywords:
            # Step 0: Clean punctuation
            k_clean = clean_pattern.sub('', k).strip()
            if not k_clean: continue
                
            mapped = k_clean # default
            
            # Step 1: Check Thesaurus
            if k_clean in self.thesaurus:
                mapped = self.thesaurus[k_clean]
            elif k_clean.lower() in self.thesaurus:
                mapped = self.thesaurus[k_clean.lower()]
            elif k_clean.title() in self.thesaurus:
                mapped = self.thesaurus[k_clean.title()]
            
            # Step 2: Filter Nulls
            if mapped is None:
                continue
                
            # Step 3: Append if valid
            if isinstance(mapped, str) and mapped.strip():
                normalized.append(mapped)
                
        return normalized

    def analyze_keyword_evolution(self, top_n: int = 10) -> pd.DataFrame:
        """
        分析关键词的时间演化

        Args:
            top_n: 每个切片取Top N关键词

        Returns:
            关键词演化DataFrame
        """
        if not self.time_slices:
            self.create_time_slices()

        evolution_data = []

        for start_year, end_year in self.time_slices:
            # 筛选该时间段的文献
            slice_df = self.df[(self.df['year'] >= start_year) & (self.df['year'] <= end_year)]

            if len(slice_df) == 0:
                continue

            # 统计关键词
            all_keywords = []
            for keywords in slice_df['keywords_list']:
                if isinstance(keywords, list):
                    # Use normalization here
                    all_keywords.extend(self._normalize_keywords(keywords))

            keyword_counts = Counter(all_keywords)
            top_keywords = keyword_counts.most_common(top_n)

            for rank, (keyword, count) in enumerate(top_keywords, 1):
                evolution_data.append({
                    'time_slice': f"{start_year}-{end_year}",
                    'start_year': start_year,
                    'end_year': end_year,
                    'keyword': keyword,
                    'count': count,
                    'rank': rank
                })

        return pd.DataFrame(evolution_data)

    def analyze_author_evolution(self, top_n: int = 10) -> pd.DataFrame:
        """
        分析作者的时间演化

        Args:
            top_n: 每个切片取Top N作者

        Returns:
            作者演化DataFrame
        """
        if not self.time_slices:
            self.create_time_slices()

        evolution_data = []

        for start_year, end_year in self.time_slices:
            slice_df = self.df[(self.df['year'] >= start_year) & (self.df['year'] <= end_year)]

            if len(slice_df) == 0:
                continue

            # 统计作者
            all_authors = []
            for authors in slice_df['authors_list']:
                if isinstance(authors, list):
                    all_authors.extend(authors)

            author_counts = Counter(all_authors)
            top_authors = author_counts.most_common(top_n)

            for rank, (author, count) in enumerate(top_authors, 1):
                evolution_data.append({
                    'time_slice': f"{start_year}-{end_year}",
                    'start_year': start_year,
                    'end_year': end_year,
                    'author': author,
                    'count': count,
                    'rank': rank
                })

        return pd.DataFrame(evolution_data)

    def detect_emerging_themes(self, min_growth_rate: float = 0.5) -> pd.DataFrame:
        """
        检测新兴研究主题

        通过分析关键词在不同时间切片的增长率来识别新兴主题。

        Args:
            min_growth_rate: 最小增长率阈值

        Returns:
            新兴主题DataFrame
        """
        keyword_evolution = self.analyze_keyword_evolution(top_n=50)

        if len(self.time_slices) < 2:
            print("时间切片数量不足，无法检测新兴主题")
            return pd.DataFrame()

        # 计算增长率
        emerging_themes = []

        for keyword in keyword_evolution['keyword'].unique():
            keyword_data = keyword_evolution[keyword_evolution['keyword'] == keyword].sort_values('start_year')

            if len(keyword_data) < 2:
                continue

            # 计算最近两个切片的增长率
            recent = keyword_data.tail(2)
            if len(recent) == 2:
                prev_count = recent.iloc[0]['count']
                curr_count = recent.iloc[1]['count']

                if prev_count > 0:
                    growth_rate = (curr_count - prev_count) / prev_count
                else:
                    growth_rate = float('inf') if curr_count > 0 else 0

                if growth_rate >= min_growth_rate:
                    emerging_themes.append({
                        'keyword': keyword,
                        'previous_count': prev_count,
                        'current_count': curr_count,
                        'growth_rate': round(growth_rate, 4),
                        'time_slice': recent.iloc[1]['time_slice']
                    })

        result_df = pd.DataFrame(emerging_themes)
        if not result_df.empty:
            result_df = result_df.sort_values('growth_rate', ascending=False)

        return result_df

    def detect_fading_themes(self, max_decline_rate: float = -0.3) -> pd.DataFrame:
        """
        检测衰退的研究主题

        Args:
            max_decline_rate: 最大衰退率阈值（负数）

        Returns:
            衰退主题DataFrame
        """
        keyword_evolution = self.analyze_keyword_evolution(top_n=50)

        if len(self.time_slices) < 2:
            print("时间切片数量不足，无法检测衰退主题")
            return pd.DataFrame()

        fading_themes = []

        for keyword in keyword_evolution['keyword'].unique():
            keyword_data = keyword_evolution[keyword_evolution['keyword'] == keyword].sort_values('start_year')

            if len(keyword_data) < 2:
                continue

            recent = keyword_data.tail(2)
            if len(recent) == 2:
                prev_count = recent.iloc[0]['count']
                curr_count = recent.iloc[1]['count']

                if prev_count > 0:
                    decline_rate = (curr_count - prev_count) / prev_count
                else:
                    decline_rate = 0

                if decline_rate <= max_decline_rate:
                    fading_themes.append({
                        'keyword': keyword,
                        'previous_count': prev_count,
                        'current_count': curr_count,
                        'decline_rate': round(decline_rate, 4),
                        'time_slice': recent.iloc[1]['time_slice']
                    })

        result_df = pd.DataFrame(fading_themes)
        if not result_df.empty:
            result_df = result_df.sort_values('decline_rate')

        return result_df

    def calculate_theme_persistence(self) -> pd.DataFrame:
        """
        计算主题持续性

        分析哪些关键词在多个时间切片中持续出现。

        Returns:
            主题持续性DataFrame
        """
        keyword_evolution = self.analyze_keyword_evolution(top_n=100)

        persistence_data = []

        for keyword in keyword_evolution['keyword'].unique():
            keyword_data = keyword_evolution[keyword_evolution['keyword'] == keyword]

            # 计算持续性指标
            n_slices = len(keyword_data)
            total_slices = len(self.time_slices)
            persistence_rate = n_slices / total_slices if total_slices > 0 else 0

            # 计算平均排名
            avg_rank = keyword_data['rank'].mean()

            # 计算趋势（上升/下降/稳定）
            if len(keyword_data) >= 2:
                first_rank = keyword_data.iloc[0]['rank']
                last_rank = keyword_data.iloc[-1]['rank']
                if last_rank < first_rank:
                    trend = '上升'
                elif last_rank > first_rank:
                    trend = '下降'
                else:
                    trend = '稳定'
            else:
                trend = '未知'

            persistence_data.append({
                'keyword': keyword,
                'persistence_rate': round(persistence_rate, 4),
                'slices_appeared': n_slices,
                'total_slices': total_slices,
                'avg_rank': round(avg_rank, 2),
                'trend': trend
            })

        result_df = pd.DataFrame(persistence_data)
        return result_df.sort_values('persistence_rate', ascending=False)

    def plot_keyword_evolution_heatmap(self, output_path: Optional[str] = None,
                                        figsize: Tuple[int, int] = (14, 10),
                                        top_n: int = 20) -> None:
        """
        绘制关键词演化热力图

        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示Top N关键词
        """
        evolution_df = self.analyze_keyword_evolution(top_n=top_n)

        if evolution_df.empty:
            print("无数据可绘制")
            return

        # 构建透视表
        pivot_data = evolution_df.pivot_table(
            index='keyword',
            columns='time_slice',
            values='count',
            fill_value=0
        )

        # 选择持续出现的主题
        persistent_themes = pivot_data[pivot_data.sum(axis=1) > 0].index[:top_n]
        plot_data = pivot_data.loc[persistent_themes]

        plt.figure(figsize=figsize)

        # 归一化每行
        plot_data_norm = plot_data.div(plot_data.max(axis=1), axis=0).fillna(0)

        im = plt.imshow(plot_data_norm.values, cmap='YlOrRd', aspect='auto')

        plt.yticks(range(len(plot_data_norm)), plot_data_norm.index)
        plt.xticks(range(len(plot_data_norm.columns)), plot_data_norm.columns, rotation=45)

        plt.xlabel('时间切片', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('关键词', fontsize=self.config.visualization.label_fontsize)
        plt.title('关键词演化热力图', fontsize=self.config.visualization.title_fontsize, fontweight='bold')

        plt.colorbar(im, label='相对频次')

        plt.tight_layout()

        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()

    def plot_theme_timeline(self, output_path: Optional[str] = None,
                            figsize: Tuple[int, int] = (14, 8),
                            top_n: int = 15) -> None:
        """
        绘制主题时间线

        展示关键词在不同时间切片的出现情况。

        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示Top N关键词
        """
        evolution_df = self.analyze_keyword_evolution(top_n=top_n)

        if evolution_df.empty:
            print("无数据可绘制")
            return

        plt.figure(figsize=figsize)

        # 获取唯一的时间切片和关键词
        time_slices = sorted(evolution_df['time_slice'].unique())
        keywords = evolution_df['keyword'].unique()[:top_n]

        colors = plt.cm.tab20(np.linspace(0, 1, len(keywords)))

        for i, keyword in enumerate(keywords):
            keyword_data = evolution_df[evolution_df['keyword'] == keyword]

            x = [time_slices.index(ts) for ts in keyword_data['time_slice']]
            y = [i] * len(x)
            sizes = keyword_data['count'] * 50  # 气泡大小表示频次

            plt.scatter(x, y, s=sizes, c=[colors[i]], alpha=0.6, label=keyword)

        plt.yticks(range(len(keywords)), keywords)
        plt.xticks(range(len(time_slices)), time_slices, rotation=45)

        plt.xlabel('时间切片', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('关键词', fontsize=self.config.visualization.label_fontsize)
        plt.title('主题演化时间线', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.grid(axis='x', alpha=0.3)

        plt.tight_layout()

        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()

    def plot_research_timeline(self, output_path: Optional[str] = None,
                                figsize: Tuple[int, int] = (14, 8)) -> None:
        """
        绘制研究时间线图

        展示文献数量随时间的分布以及重要时间节点。

        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        if self.df.empty or 'year' not in self.df.columns:
            print("数据不足，无法绘制研究时间线")
            return

        # 按年份统计文献数量
        year_counts = self.df['year'].value_counts().sort_index()

        if year_counts.empty:
            print("没有有效的年份数据")
            return

        plt.figure(figsize=figsize)

        # 绘制面积图
        plt.fill_between(year_counts.index, year_counts.values, alpha=0.3, color='steelblue')
        plt.plot(year_counts.index, year_counts.values, marker='o', linewidth=2, markersize=6, color='steelblue')

        plt.xlabel('年份', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('文献数量', fontsize=self.config.visualization.label_fontsize)
        plt.title('研究时间线分布', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.grid(True, alpha=0.3)

        # 标注峰值年份
        max_year = year_counts.idxmax()
        max_count = year_counts.max()
        plt.annotate(f'峰值: {max_year}\n({max_count}篇)',
                    xy=(max_year, max_count),
                    xytext=(10, 20), textcoords='offset points',
                    bbox=dict(boxstyle='round,pad=0.5', fc='yellow', alpha=0.7),
                    arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))

        plt.tight_layout()

        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()

    def plot_emerging_themes(self, output_path: Optional[str] = None,
                              figsize: Tuple[int, int] = (12, 8),
                              top_n: int = 10) -> None:
        """
        绘制新兴主题图

        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示Top N新兴主题
        """
        emerging_df = self.detect_emerging_themes()

        if emerging_df.empty:
            print("未检测到新兴主题")
            return

        top_emerging = emerging_df.head(top_n)

        plt.figure(figsize=figsize)

        colors = plt.cm.Reds(np.linspace(0.4, 0.9, len(top_emerging)))

        bars = plt.barh(range(len(top_emerging)), top_emerging['growth_rate'], color=colors)

        plt.yticks(range(len(top_emerging)), top_emerging['keyword'])
        plt.xlabel('增长率', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('关键词', fontsize=self.config.visualization.label_fontsize)
        plt.title('新兴研究主题', fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.grid(axis='x', alpha=0.3)

        # 添加数值标签
        for i, (bar, rate) in enumerate(zip(bars, top_emerging['growth_rate'])):
            plt.text(rate + 0.05, i, f'{rate:.2f}', va='center', fontsize=9)

        plt.tight_layout()

        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()

    def print_report(self) -> None:
        """
        打印时间切片分析报告
        """
        print("="*60)
        print("时间切片分析报告")
        print("="*60)

        # 时间切片信息
        print(f"\n【时间切片设置】")
        print(f"  切片数量: {len(self.time_slices)}")
        for i, (start, end) in enumerate(self.time_slices, 1):
            slice_df = self.df[(self.df['year'] >= start) & (self.df['year'] <= end)]
            print(f"  切片 {i}: {start}-{end} ({len(slice_df)} 篇文献)")

        # 新兴主题
        print(f"\n【新兴研究主题】")
        emerging = self.detect_emerging_themes()
        if not emerging.empty:
            print(emerging.head(10).to_string(index=False))
        else:
            print("  未检测到显著的新兴主题")

        # 衰退主题
        print(f"\n【衰退研究主题】")
        fading = self.detect_fading_themes()
        if not fading.empty:
            print(fading.head(10).to_string(index=False))
        else:
            print("  未检测到显著的衰退主题")

        # 持续性分析
        print(f"\n【主题持续性分析】")
        persistence = self.calculate_theme_persistence()
        if not persistence.empty:
            print("持续性最高的主题:")
            print(persistence.head(10).to_string(index=False))


if __name__ == "__main__":
    from data_loader import BibDataLoader
    from config import configure_analysis

    configure_analysis()

    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()

    analyzer = TemporalSliceAnalyzer(df)
    analyzer.create_time_slices(slice_type='equal', n_slices=5)
    analyzer.print_report()
    analyzer.plot_keyword_evolution_heatmap("refs/plots/keyword_evolution_heatmap.png")
    analyzer.plot_theme_timeline("refs/plots/theme_timeline.png")
    analyzer.plot_emerging_themes("refs/plots/emerging_themes.png")
