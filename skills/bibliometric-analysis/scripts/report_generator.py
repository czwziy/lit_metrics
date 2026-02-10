"""
报告生成器模块

生成结构化的文献计量学分析报告，支持Markdown格式。
可直接用于论文写作和学术汇报。
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any

import pandas as pd

from config import get_config


class ReportGenerator:
    """
    文献计量学分析报告生成器
    
    生成包含所有分析结果的Markdown报告，包含：
    - 执行摘要
    - 详细分析结果
    - 可视化图表
    - 可直接用于论文的Results段落
    """
    
    def __init__(self, output_dir: str = "refs/plots"):
        """
        初始化报告生成器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = output_dir
        self.report_sections: List[Dict[str, Any]] = []
        self.figures: List[Dict[str, str]] = []
        self.config = get_config()
        
    def add_section(self, title: str, content: str, level: int = 2) -> None:
        """
        添加报告章节
        
        Args:
            title: 章节标题
            content: 章节内容
            level: 标题级别 (1-6)
        """
        self.report_sections.append({
            'title': title,
            'content': content,
            'level': level
        })
    
    def add_figure(self, figure_path: str, caption: str, 
                   alt_text: Optional[str] = None) -> None:
        """
        添加图表
        
        Args:
            figure_path: 图表文件路径
            caption: 图表标题
            alt_text: 替代文本
        """
        self.figures.append({
            'path': figure_path,
            'caption': caption,
            'alt_text': alt_text or caption
        })
    
    def generate_executive_summary(self, stats: Dict[str, Any]) -> str:
        """
        生成执行摘要
        
        Args:
            stats: 统计信息字典
        
        Returns:
            执行摘要Markdown文本
        """
        summary = f"""## 执行摘要

本报告基于 **{stats.get('total_publications', 'N/A')}** 篇文献的计量学分析，
时间跨度为 **{stats.get('year_range', 'N/A')}** 年。

### 核心发现

- **发文趋势**: 该领域研究{'呈上升趋势' if stats.get('growth_trend') == 'up' else '发展稳定'}
- **核心作者**: 识别出 {stats.get('top_authors_count', 'N/A')} 位高产作者
- **主要期刊**: 文献分布于 {stats.get('unique_journals', 'N/A')} 种期刊
- **研究热点**: 高频关键词包括 {stats.get('top_keywords', 'N/A')}
- **国际合作**: {'合作网络紧密' if stats.get('collaboration_density', 0) > 0.1 else '合作较为分散'}

### 研究前沿

{stats.get('research_fronts', '基于突现词和共被引分析识别研究前沿主题。')}

---

"""
        return summary
    
    def generate_results_section(self, data: Dict[str, Any]) -> str:
        """
        生成可直接用于论文Results段落的文本
        
        Args:
            data: 分析数据
        
        Returns:
            Results段落文本
        """
        results = """## Results

### Publication Trends

"""
        
        # 发文趋势
        if 'yearly_counts' in data:
            yearly = data['yearly_counts']
            total = yearly['count'].sum() if 'count' in yearly.columns else 'N/A'
            peak_year = yearly.loc[yearly['count'].idxmax(), 'year'] if 'count' in yearly.columns else 'N/A'
            peak_count = yearly['count'].max() if 'count' in yearly.columns else 'N/A'
            
            results += f"""A total of **{total}** publications were identified from {yearly['year'].min()} to {yearly['year'].max()}. 
The annual publication output showed {'an increasing trend' if data.get('trend') == 'up' else 'a stable pattern'}, 
with the peak in **{peak_year}** ({peak_count} publications).

"""
        
        # 作者分析
        if 'author_stats' in data:
            author_stats = data['author_stats']
            top_author = author_stats.iloc[0] if not author_stats.empty else None
            if top_author is not None:
                results += f"""### Author Analysis

The analysis identified **{len(author_stats)}** unique authors. 
{top_author.get('author', 'The top author')} was the most productive author with 
**{top_author.get('publications', 'N/A')}** publications. 

"""
        
        # 期刊分析
        if 'journal_stats' in data:
            journal_stats = data['journal_stats']
            top_journal = journal_stats.iloc[0] if not journal_stats.empty else None
            if top_journal is not None:
                results += f"""### Journal Distribution

Publications were distributed across **{len(journal_stats)}** journals. 
*{top_journal.get('journal', 'The top journal')}* was the most frequent journal 
({top_journal.get('article_count', 'N/A')} articles, {top_journal.get('percentage', 'N/A')}%).

"""
        
        # 关键词分析
        if 'keyword_stats' in data:
            keyword_stats = data['keyword_stats']
            top_keywords = keyword_stats.head(5)['keyword'].tolist() if not keyword_stats.empty else []
            if top_keywords:
                results += f"""### Keyword Analysis
        
The co-occurrence analysis of keywords revealed the main research themes. 
The most frequent keywords were: {', '.join([f'**{kw}**' for kw in top_keywords])}.
"""

        # 聚类分析 (新增)
        if 'keyword_clusters' in data and data['keyword_clusters']:
            clusters = data['keyword_clusters'].get('clusters', [])
            if clusters:
                results += """
#### Research Themes (Clustering)

The co-occurrence network was further analyzed using the Louvain clustering algorithm, identifying **{}** main research clusters:

""".format(len(clusters))
                for c in clusters[:5]:  # Show top 5 clusters
                    keywords_str = ', '.join(c['top_keywords'])
                    results += f"- **Cluster {c['id']+1} ({c['label']})**: Focused on *{keywords_str}*, etc.\n"
                results += "\n"
        
        results += """---

"""
        return results
    
    def generate_markdown_report(self, output_path: str,
                                  title: str = "文献计量学分析报告",
                                  metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        生成完整的Markdown报告
        
        Args:
            output_path: 输出文件路径
            title: 报告标题
            metadata: 元数据信息
        
        Returns:
            生成的报告内容
        """
        report_lines = []
        
        # 报告头
        report_lines.append(f"# {title}")
        report_lines.append("")
        report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        if metadata:
            report_lines.append("## 分析参数")
            report_lines.append("")
            for key, value in metadata.items():
                report_lines.append(f"- **{key}**: {value}")
            report_lines.append("")
        
        report_lines.append("---")
        report_lines.append("")
        
        # 执行摘要
        if metadata and 'summary' in metadata:
            report_lines.append(self.generate_executive_summary(metadata['summary']))
        
        # 各章节
        for section in self.report_sections:
            header = '#' * section['level']
            report_lines.append(f"{header} {section['title']}")
            report_lines.append("")
            report_lines.append(section['content'])
            report_lines.append("")
        
        # 图表
        if self.figures:
            report_lines.append("## 可视化图表")
            report_lines.append("")
            
            for i, fig in enumerate(self.figures, 1):
                # 使用相对路径
                rel_path = os.path.relpath(fig['path'], os.path.dirname(output_path))
                report_lines.append(f"### 图{i}: {fig['caption']}")
                report_lines.append("")
                report_lines.append(f"![{fig['alt_text']}]({rel_path})")
                report_lines.append("")
        
        # 报告尾
        report_lines.append("---")
        report_lines.append("")
        report_lines.append("*本报告由文献计量学分析系统自动生成*")
        
        # 写入文件
        report_content = '\n'.join(report_lines)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        print(f"报告已生成: {output_path}")
        return report_content
    
    def generate_json_report(self, output_path: str,
                              data: Dict[str, Any]) -> str:
        """
        生成JSON格式的结构化报告
        
        Args:
            output_path: 输出文件路径
            data: 分析数据
        
        Returns:
            JSON字符串
        """
        report_data = {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'version': '2.0'
            },
            'sections': self.report_sections,
            'figures': self.figures,
            'data': data
        }
        
        json_content = json.dumps(report_data, ensure_ascii=False, indent=2)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(json_content)
        
        print(f"JSON报告已生成: {output_path}")
        return json_content
    
    def create_summary_table(self, data: Dict[str, Any]) -> str:
        """
        生成汇总表格
        
        Args:
            data: 分析数据
        
        Returns:
            Markdown表格
        """
        table = """| 指标 | 数值 |
|------|------|
"""
        
        metrics = [
            ('总文献数', data.get('total_publications', 'N/A')),
            ('时间跨度', data.get('year_range', 'N/A')),
            ('唯一作者数', data.get('unique_authors', 'N/A')),
            ('唯一期刊数', data.get('unique_journals', 'N/A')),
            ('唯一关键词数', data.get('unique_keywords', 'N/A')),
            ('平均被引频次', data.get('avg_citations', 'N/A')),
            ('H-index', data.get('h_index', 'N/A')),
            ('Price指数', data.get('price_index', 'N/A')),
        ]
        
        for metric, value in metrics:
            table += f"| {metric} | {value} |\n"
        
        return table


def generate_automated_report(output_dir: str,
                               bib_data: pd.DataFrame,
                               analysis_results: Dict[str, Any],
                               title: str = "文献计量学分析报告") -> str:
    """
    自动生成完整报告的便捷函数
    
    Args:
        output_dir: 输出目录
        bib_data: 文献数据
        analysis_results: 各分析模块的结果
        title: 报告标题
    
    Returns:
        生成的报告路径
    """
    generator = ReportGenerator(output_dir)
    
    # 汇总统计
    summary_stats = {
        'total_publications': len(bib_data),
        'year_range': f"{bib_data['year'].min()} - {bib_data['year'].max()}" if 'year' in bib_data.columns else 'N/A',
        'unique_authors': analysis_results.get('author_count', 'N/A'),
        'unique_journals': analysis_results.get('journal_count', 'N/A'),
        'unique_keywords': analysis_results.get('keyword_count', 'N/A'),
        'growth_trend': analysis_results.get('growth_trend', 'stable'),
        'collaboration_density': analysis_results.get('collaboration_density', 0),
        'top_keywords': ', '.join(analysis_results.get('top_keywords', [])[:5]),
        'top_authors_count': len(analysis_results.get('top_authors', [])),
        'research_fronts': analysis_results.get('research_fronts_description', '')
    }
    
    # 执行摘要
    generator.add_section(
        "执行摘要",
        generator.generate_executive_summary(summary_stats),
        level=2
    )
    
    # 汇总表格
    generator.add_section(
        "数据概览",
        generator.create_summary_table(summary_stats),
        level=2
    )
    
    # 添加各分析模块的结果
    for section_name, content in analysis_results.get('sections', {}).items():
        generator.add_section(section_name, content, level=2)
    
    # 添加图表
    for fig_name, fig_path in analysis_results.get('figures', {}).items():
        generator.add_figure(fig_path, fig_name)
    
    # Results段落
    generator.add_section(
        "论文Results段落",
        generator.generate_results_section(analysis_results),
        level=2
    )
    
    # 生成报告
    report_path = os.path.join(output_dir, "bibliometric_report.md")
    generator.generate_markdown_report(
        report_path,
        title=title,
        metadata={
            '分析文献数': len(bib_data),
            '生成时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'summary': summary_stats
        }
    )
    
    return report_path


if __name__ == "__main__":
    # 示例用法
    generator = ReportGenerator("refs/plots")
    
    # 添加示例章节
    generator.add_section(
        "发文趋势分析",
        "本领域研究呈现明显的上升趋势，近5年发文量增长迅速。",
        level=2
    )
    
    generator.add_section(
        "作者合作网络",
        "识别出3个主要合作群体，核心作者包括张三、李四等。",
        level=2
    )
    
    # 添加示例图表
    generator.add_figure(
        "refs/plots/publication_trend.png",
        "年度发文量趋势图",
        "发文趋势"
    )
    
    # 生成报告
    generator.generate_markdown_report(
        "refs/plots/example_report.md",
        title="示例文献计量学报告"
    )
