#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
密度图可视化模块
实现双变量密度图、Hexbin密度图等高级可视化功能
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import gaussian_kde
import warnings
warnings.filterwarnings('ignore')


class DensityVisualizer:
    """密度图可视化器"""
    
    def __init__(self, df: pd.DataFrame):
        """
        初始化密度图可视化器
        
        Args:
            df: 文献数据DataFrame
        """
        self.df = df.copy()
        
    def plot_year_citation_density(self, output_path: Optional[str] = None,
                                    figsize: Tuple[int, int] = (12, 10)) -> None:
        """
        绘制年份-被引频次双变量密度图（KDE）
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
        """
        if 'year' not in self.df.columns or 'citations' not in self.df.columns:
            print("警告: 缺少year或citations列，无法绘制密度图")
            return
        
        # 数据准备
        df_clean = self.df[['year', 'citations']].dropna()
        df_clean['year'] = pd.to_numeric(df_clean['year'], errors='coerce')
        df_clean['citations'] = pd.to_numeric(df_clean['citations'], errors='coerce')
        df_clean = df_clean.dropna()
        
        if len(df_clean) < 10:
            print("警告: 有效数据点过少，无法绘制密度图")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=figsize,
                                gridspec_kw={'width_ratios': [4, 1],
                                            'height_ratios': [1, 4],
                                            'wspace': 0.05,
                                            'hspace': 0.05})
        
        # 主图：双变量密度图
        ax_main = axes[1, 0]
        ax_top = axes[0, 0]
        ax_right = axes[1, 1]
        ax_corner = axes[0, 1]
        ax_corner.axis('off')
        
        x = df_clean['year'].values
        y = df_clean['citations'].values
        
        # 限制citations范围（避免极端值影响可视化）
        y_cap = np.percentile(y, 95)
        y_display = np.minimum(y, y_cap)
        
        # 绘制双变量KDE
        try:
            sns.kdeplot(x=x, y=y_display, ax=ax_main, cmap='YlOrRd',
                       fill=True, thresh=0.05, levels=100)
        except Exception:
            # 如果KDE失败，使用散点图
            ax_main.scatter(x, y_display, alpha=0.3, s=10, c='steelblue')
        
        ax_main.set_xlabel('Publication Year', fontsize=11)
        ax_main.set_ylabel('Citation Count', fontsize=11)
        ax_main.set_title('Year-Citation Density Distribution', fontsize=12, fontweight='bold')
        
        # 顶部：年份分布
        ax_top.hist(x, bins=30, color='steelblue', edgecolor='white', alpha=0.7)
        ax_top.set_xlim(ax_main.get_xlim())
        ax_top.axis('off')
        
        # 右侧：被引频次分布
        ax_right.hist(y_display, bins=30, orientation='horizontal',
                     color='darkorange', edgecolor='white', alpha=0.7)
        ax_right.set_ylim(ax_main.get_ylim())
        ax_right.axis('off')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"密度图已保存至: {output_path}")
        else:
            plt.savefig('year_citation_density.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def plot_hexbin_density(self, x_col: str, y_col: str,
                           output_path: Optional[str] = None,
                           gridsize: int = 30,
                           figsize: Tuple[int, int] = (12, 10)) -> None:
        """
        绘制Hexbin密度图
        
        Args:
            x_col: X轴列名
            y_col: Y轴列名
            output_path: 输出文件路径
            gridsize: 网格大小
            figsize: 图像尺寸
        """
        if x_col not in self.df.columns or y_col not in self.df.columns:
            print(f"警告: 缺少{x_col}或{y_col}列")
            return
        
        # 数据准备
        df_clean = self.df[[x_col, y_col]].dropna()
        df_clean[x_col] = pd.to_numeric(df_clean[x_col], errors='coerce')
        df_clean[y_col] = pd.to_numeric(df_clean[y_col], errors='coerce')
        df_clean = df_clean.dropna()
        
        if len(df_clean) < 10:
            print("警告: 有效数据点过少")
            return
        
        fig, ax = plt.subplots(figsize=figsize)
        
        x = df_clean[x_col].values
        y = df_clean[y_col].values
        
        # 限制Y轴范围（95百分位）
        y_cap = np.percentile(y, 95)
        y_display = np.minimum(y, y_cap)
        
        # 绘制Hexbin图
        hb = ax.hexbin(x, y_display, gridsize=gridsize, cmap='YlOrRd',
                      mincnt=1, edgecolors='white', linewidths=0.5)
        
        # 添加颜色条
        cb = plt.colorbar(hb, ax=ax)
        cb.set_label('Count', fontsize=10)
        
        ax.set_xlabel(x_col.replace('_', ' ').title(), fontsize=11)
        ax.set_ylabel(y_col.replace('_', ' ').title(), fontsize=11)
        ax.set_title(f'{x_col.replace("_", " ").title()} vs {y_col.replace("_", " ").title()} Density',
                    fontsize=12, fontweight='bold')
        
        # 添加趋势线
        try:
            z = np.polyfit(x, y_display, 1)
            p = np.poly1d(z)
            ax.plot(sorted(x), p(sorted(x)), "r--", alpha=0.8, linewidth=2,
                   label=f'Trend: y={z[0]:.2f}x+{z[1]:.2f}')
            ax.legend()
        except Exception:
            pass
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"Hexbin图已保存至: {output_path}")
        else:
            plt.savefig(f'{x_col}_{y_col}_hexbin.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def plot_author_productivity_density(self, output_path: Optional[str] = None) -> None:
        """
        绘制作者生产力密度图（发文量vs被引量）
        
        Args:
            output_path: 输出文件路径
        """
        if 'authors' not in self.df.columns or 'citations' not in self.df.columns:
            print("警告: 缺少authors或citations列")
            return
        
        # 计算每位作者的发文量和总被引量
        author_stats = {}
        
        for _, row in self.df.iterrows():
            authors = row.get('authors', '')
            citations = pd.to_numeric(row.get('citations', 0), errors='coerce') or 0
            
            if pd.isna(authors) or not authors:
                continue
            
            # 解析作者
            if isinstance(authors, str):
                author_list = [a.strip() for a in authors.split(';') if a.strip()]
            elif isinstance(authors, list):
                author_list = authors
            else:
                continue
            
            for author in author_list:
                if author not in author_stats:
                    author_stats[author] = {'papers': 0, 'citations': 0}
                author_stats[author]['papers'] += 1
                author_stats[author]['citations'] += citations
        
        if len(author_stats) < 10:
            print("警告: 作者数据不足")
            return
        
        # 转换为DataFrame
        stats_df = pd.DataFrame.from_dict(author_stats, orient='index')
        stats_df = stats_df[stats_df['papers'] >= 1]  # 至少1篇论文
        
        fig, axes = plt.subplots(1, 2, figsize=(16, 7))
        
        # 左图：双变量密度图
        x = stats_df['papers'].values
        y = stats_df['citations'].values
        
        # 限制范围
        x_cap = np.percentile(x, 95)
        y_cap = np.percentile(y, 95)
        x_display = np.minimum(x, x_cap)
        y_display = np.minimum(y, y_cap)
        
        try:
            sns.kdeplot(x=x_display, y=y_display, ax=axes[0], cmap='YlGnBu',
                       fill=True, thresh=0.05, levels=100)
        except Exception:
            axes[0].scatter(x_display, y_display, alpha=0.4, s=30, c='steelblue')
        
        axes[0].set_xlabel('Number of Papers', fontsize=11)
        axes[0].set_ylabel('Total Citations', fontsize=11)
        axes[0].set_title('Author Productivity Density', fontsize=12, fontweight='bold')
        
        # 添加趋势线
        try:
            z = np.polyfit(x_display, y_display, 1)
            p = np.poly1d(z)
            axes[0].plot(sorted(x_display), p(sorted(x_display)), "r--",
                        alpha=0.8, linewidth=2)
        except Exception:
            pass
        
        # 右图：Hexbin图
        hb = axes[1].hexbin(x_display, y_display, gridsize=25, cmap='YlGnBu',
                           mincnt=1, edgecolors='white', linewidths=0.5)
        cb = plt.colorbar(hb, ax=axes[1])
        cb.set_label('Number of Authors', fontsize=10)
        
        axes[1].set_xlabel('Number of Papers', fontsize=11)
        axes[1].set_ylabel('Total Citations', fontsize=11)
        axes[1].set_title('Author Productivity Hexbin', fontsize=12, fontweight='bold')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"作者生产力密度图已保存至: {output_path}")
        else:
            plt.savefig('author_productivity_density.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def plot_journal_impact_density(self, output_path: Optional[str] = None) -> None:
        """
        绘制期刊影响力密度图（发文量vs平均被引）
        
        Args:
            output_path: 输出文件路径
        """
        if 'journal' not in self.df.columns or 'citations' not in self.df.columns:
            print("警告: 缺少journal或citations列")
            return
        
        # 计算每个期刊的统计
        journal_stats = self.df.groupby('journal').agg({
            'citations': ['count', 'mean', 'sum']
        }).reset_index()
        journal_stats.columns = ['journal', 'paper_count', 'avg_citations', 'total_citations']
        
        # 过滤（至少2篇论文）
        journal_stats = journal_stats[journal_stats['paper_count'] >= 2]
        
        if len(journal_stats) < 10:
            print("警告: 期刊数据不足")
            return
        
        fig, ax = plt.subplots(figsize=(12, 10))
        
        x = journal_stats['paper_count'].values
        y = journal_stats['avg_citations'].values
        
        # 限制范围
        x_cap = np.percentile(x, 95)
        y_cap = np.percentile(y, 95)
        x_display = np.minimum(x, x_cap)
        y_display = np.minimum(y, y_cap)
        
        # 绘制密度图
        try:
            sns.kdeplot(x=x_display, y=y_display, ax=ax, cmap='plasma',
                       fill=True, thresh=0.05, levels=100)
        except Exception:
            ax.scatter(x_display, y_display, alpha=0.5, s=50, c='steelblue')
        
        # 标注高影响力期刊
        top_journals = journal_stats.nlargest(5, 'avg_citations')
        for _, row in top_journals.iterrows():
            if row['paper_count'] <= x_cap and row['avg_citations'] <= y_cap:
                ax.annotate(row['journal'][:20],
                           xy=(row['paper_count'], row['avg_citations']),
                           xytext=(5, 5), textcoords='offset points',
                           fontsize=8, alpha=0.8,
                           bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.3))
        
        ax.set_xlabel('Number of Papers in Journal', fontsize=11)
        ax.set_ylabel('Average Citations per Paper', fontsize=11)
        ax.set_title('Journal Impact Density Distribution', fontsize=12, fontweight='bold')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"期刊影响力密度图已保存至: {output_path}")
        else:
            plt.savefig('journal_impact_density.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def plot_keyword_temporal_density(self, output_path: Optional[str] = None,
                                     top_n_keywords: int = 10) -> None:
        """
        绘制关键词时间密度图（关键词出现的时间分布）
        
        Args:
            output_path: 输出文件路径
            top_n_keywords: 显示前N个关键词
        """
        if 'keywords' not in self.df.columns or 'year' not in self.df.columns:
            print("警告: 缺少keywords或year列")
            return
        
        # 提取关键词
        keyword_years = []
        
        for _, row in self.df.iterrows():
            keywords = row.get('keywords', '')
            year = pd.to_numeric(row.get('year'), errors='coerce')
            
            if pd.isna(keywords) or pd.isna(year):
                continue
            
            # 解析关键词
            if isinstance(keywords, str):
                kw_list = [k.strip().lower() for k in keywords.split(',') if k.strip()]
            elif isinstance(keywords, list):
                kw_list = [str(k).strip().lower() for k in keywords]
            else:
                continue
            
            for kw in kw_list:
                keyword_years.append({'keyword': kw, 'year': int(year)})
        
        if not keyword_years:
            print("警告: 没有有效的关键词数据")
            return
        
        kw_df = pd.DataFrame(keyword_years)
        
        # 获取高频关键词
        top_keywords = kw_df['keyword'].value_counts().head(top_n_keywords).index.tolist()
        
        fig, axes = plt.subplots(len(top_keywords), 1, figsize=(14, 2*len(top_keywords)))
        if len(top_keywords) == 1:
            axes = [axes]
        
        for idx, keyword in enumerate(top_keywords):
            ax = axes[idx]
            keyword_data = kw_df[kw_df['keyword'] == keyword]['year']
            
            if len(keyword_data) > 0:
                # 绘制密度曲线
                try:
                    sns.kdeplot(data=keyword_data, ax=ax, fill=True,
                               color=plt.cm.tab10(idx), alpha=0.7)
                except Exception:
                    ax.hist(keyword_data, bins=20, alpha=0.7, color=plt.cm.tab10(idx))
                
                ax.set_xlabel('Year', fontsize=9)
                ax.set_ylabel('Density', fontsize=9)
                ax.set_title(f'{keyword.title()} (n={len(keyword_data)})',
                            fontsize=10, fontweight='bold')
                ax.set_xlim(kw_df['year'].min(), kw_df['year'].max())
        
        plt.suptitle('Keyword Temporal Density Distribution', fontsize=14, fontweight='bold', y=1.00)
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"关键词时间密度图已保存至: {output_path}")
        else:
            plt.savefig('keyword_temporal_density.png', dpi=300, bbox_inches='tight')
            
        plt.close()
    
    def plot_citation_latency_density(self, output_path: Optional[str] = None) -> None:
        """
        绘制引用延迟密度图（发表年份vs首次被引延迟）
        
        Args:
            output_path: 输出文件路径
        """
        # 这需要引用数据，简化版本使用当前年份作为替代
        if 'year' not in self.df.columns or 'citations' not in self.df.columns:
            print("警告: 缺少year或citations列")
            return
        
        current_year = pd.Timestamp.now().year
        
        df_clean = self.df[['year', 'citations']].dropna()
        df_clean['year'] = pd.to_numeric(df_clean['year'], errors='coerce')
        df_clean['citations'] = pd.to_numeric(df_clean['citations'], errors='coerce')
        df_clean = df_clean.dropna()
        
        # 计算"引用年龄"（当前年份 - 发表年份）
        df_clean['paper_age'] = current_year - df_clean['year']
        df_clean = df_clean[df_clean['paper_age'] > 0]
        
        # 计算引用速率（被引量/年龄）
        df_clean['citation_rate'] = df_clean['citations'] / df_clean['paper_age']
        
        fig, axes = plt.subplots(1, 2, figsize=(16, 7))
        
        # 左图：年龄vs总被引密度
        x1 = df_clean['paper_age'].values
        y1 = df_clean['citations'].values
        y1_cap = np.percentile(y1, 95)
        y1_display = np.minimum(y1, y1_cap)
        
        try:
            sns.kdeplot(x=x1, y=y1_display, ax=axes[0], cmap='viridis',
                       fill=True, thresh=0.05, levels=100)
        except Exception:
            axes[0].scatter(x1, y1_display, alpha=0.3, s=10)
        
        axes[0].set_xlabel('Paper Age (Years)', fontsize=11)
        axes[0].set_ylabel('Total Citations', fontsize=11)
        axes[0].set_title('Citation Accumulation by Paper Age', fontsize=12, fontweight='bold')
        
        # 右图：年龄vs引用速率密度
        y2 = df_clean['citation_rate'].values
        y2_cap = np.percentile(y2, 95)
        y2_display = np.minimum(y2, y2_cap)
        
        try:
            sns.kdeplot(x=x1, y=y2_display, ax=axes[1], cmap='plasma',
                       fill=True, thresh=0.05, levels=100)
        except Exception:
            axes[1].scatter(x1, y2_display, alpha=0.3, s=10)
        
        axes[1].set_xlabel('Paper Age (Years)', fontsize=11)
        axes[1].set_ylabel('Citations per Year', fontsize=11)
        axes[1].set_title('Citation Rate by Paper Age', fontsize=12, fontweight='bold')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"引用延迟密度图已保存至: {output_path}")
        else:
            plt.savefig('citation_latency_density.png', dpi=300, bbox_inches='tight')
            
        plt.close()


# 便捷函数
def create_all_density_plots(df: pd.DataFrame, output_dir: str = "refs/plots") -> None:
    """
    创建所有密度图
    
    Args:
        df: 文献数据DataFrame
        output_dir: 输出目录
    """
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    visualizer = DensityVisualizer(df)
    
    print("生成密度可视化图...")
    
    # 年份-被引密度图
    visualizer.plot_year_citation_density(
        os.path.join(output_dir, "year_citation_density.png")
    )
    
    # Hexbin图
    if 'year' in df.columns and 'citations' in df.columns:
        visualizer.plot_hexbin_density(
            'year', 'citations',
            os.path.join(output_dir, "year_citation_hexbin.png")
        )
    
    # 作者生产力密度图
    visualizer.plot_author_productivity_density(
        os.path.join(output_dir, "author_productivity_density.png")
    )
    
    # 期刊影响力密度图
    visualizer.plot_journal_impact_density(
        os.path.join(output_dir, "journal_impact_density.png")
    )
    
    # 关键词时间密度图
    visualizer.plot_keyword_temporal_density(
        os.path.join(output_dir, "keyword_temporal_density.png")
    )
    
    # 引用延迟密度图
    visualizer.plot_citation_latency_density(
        os.path.join(output_dir, "citation_latency_density.png")
    )
    
    print(f"所有密度图已保存到: {output_dir}")
