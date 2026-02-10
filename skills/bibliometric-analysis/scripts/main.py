"""
文献计量学分析主程序

整合所有分析模块，提供完整的文献计量学分析流程。
"""

import os
import sys
import argparse
from datetime import datetime
from typing import Optional

# 导入配置和工具
from config import configure_analysis, get_config
from exceptions import DataValidationError, DataLoadingError
from utils import ensure_directory

# 导入分析模块
from data_loader import BibDataLoader
from publication_trend import PublicationTrendAnalyzer
from author_analysis import AuthorAnalyzer
from journal_analysis import JournalAnalyzer
from keyword_analysis import KeywordAnalyzer
from institution_analysis import InstitutionAnalyzer
from citation_analysis import CitationAnalyzer
from burst_detection import KleinbergBurstDetector
from price_index import PriceIndexAnalyzer
from cocitation_analysis import CocitationAnalyzer
from temporal_slice import TemporalSliceAnalyzer
from bibliographic_coupling import BibliographicCouplingAnalyzer
from density_visualization import DensityVisualizer, create_all_density_plots
from report_generator import ReportGenerator, generate_automated_report


class DualLogger:
    """
    双日志记录器

    同时将内容输出到终端和日志文件。
    """

    def __init__(self, filepath: str):
        self.terminal = sys.stdout
        self.logfile = open(filepath, "w", encoding='utf-8')

    def write(self, message: str) -> None:
        self.terminal.write(message)
        self.logfile.write(message)
        self.logfile.flush()

    def flush(self) -> None:
        self.terminal.flush()
        self.logfile.flush()

    def close(self) -> None:
        """关闭日志文件"""
        if self.logfile and not self.logfile.closed:
            self.logfile.close()


def create_output_directories(output_dir: str = "refs/plots") -> None:
    """创建输出目录"""
    ensure_directory(output_dir)


def run_full_analysis(bib_file: str, output_dir: str = "refs/plots", 
                      thesaurus_path: Optional[str] = None) -> int:
    """
    运行完整的文献计量学分析
    
    Args:
        bib_file: BibTeX文件路径
        output_dir: 输出目录
        thesaurus_path: 词表文件路径
    
    Returns:
        处理的文献数量
    """
    print("="*70)
    print("文献计量学分析系统 v2.0")
    print("="*70)
    
    create_output_directories(output_dir)
    
    # 0. 加载词表 (新增)
    thesaurus = {}
    
    # 优先使用传入的路径，其次使用配置文件的路径
    actual_thesaurus_path = thesaurus_path or get_config().data.thesaurus
    
    if actual_thesaurus_path and os.path.exists(actual_thesaurus_path):
        try:
            import json
            with open(actual_thesaurus_path, 'r', encoding='utf-8') as f:
                thesaurus = json.load(f)
            print(f"\n[Info] 已加载词表: {len(thesaurus)} 条规则")
        except Exception as e:
            print(f"\n[Warning] 词表加载失败: {e}")

    # 1. 数据加载（传入词表路径进行关键词规范化）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 1. 加载BibTeX数据...")
    try:
        loader = BibDataLoader(bib_file, thesaurus_path=actual_thesaurus_path)
        df = loader.to_dataframe()
        print(f"    加载完成: {len(df)} 篇文献")
        print(f"    数据摘要: {loader.get_summary()}")
    except Exception as e:
        raise DataLoadingError(str(e), file_path=bib_file)
    
    # 2. 发文趋势分析
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 2. 发文趋势分析...")
    trend_analyzer = PublicationTrendAnalyzer(df)
    trend_analyzer.print_report()
    
    config = get_config()
    if config.output_control.plot_trend:
        trend_analyzer.plot_yearly_publications(
            os.path.join(output_dir, "publication_trend.png"),
            start_year=config.trend.start_year, 
            end_year=config.trend.end_year
        )
    if config.trend.plot_growth_rate and config.output_control.plot_growth:
        trend_analyzer.plot_growth_rate(
            os.path.join(output_dir, "growth_rate.png")
        )
    
    # 3. 作者分析
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 3. 作者分析...")
    author_analyzer = AuthorAnalyzer(df, enable_disambiguation=True)
    author_analyzer.print_report()
    
    # 保存作者-单位关联表
    author_affil_path = os.path.join(output_dir, "author_affiliations.csv")
    author_analyzer.save_author_affiliation_table(author_affil_path)
    
    if config.output_control.plot_author_bar:
        author_analyzer.plot_top_authors(
            os.path.join(output_dir, "top_authors.png"), 
            top_n=config.analysis.top_n_authors
        )
    if config.output_control.plot_author_network:
        author_analyzer.plot_collaboration_network(
            os.path.join(output_dir, "author_collaboration.png"),
            threshold=config.network.collaboration_threshold, 
            max_nodes=config.network.max_nodes
        )
    if config.output_control.plot_lotka:
        author_analyzer.plot_lotkas_law(
            os.path.join(output_dir, "lotkas_law.png")
        )
    
    # 4. 期刊分析
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 4. 期刊分析...")
    journal_analyzer = JournalAnalyzer(df)
    journal_analyzer.print_report()
    if config.output_control.plot_journal_bar:
        journal_analyzer.plot_top_journals(
            os.path.join(output_dir, "top_journals.png"), 
            top_n=config.analysis.top_n_journals
        )
    if config.output_control.plot_journal_dist:
        journal_analyzer.plot_journal_distribution(
            os.path.join(output_dir, "journal_distribution.png")
        )
    
    # 5. 关键词分析
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 5. 关键词分析...")
    keyword_analyzer = KeywordAnalyzer(df)
    keyword_analyzer.print_report()
    if config.output_control.plot_keyword_bar:
        keyword_analyzer.plot_top_keywords(
            os.path.join(output_dir, "top_keywords.png"), 
            top_n=config.analysis.top_n_keywords
        )
    if config.output_control.plot_keyword_cloud:
        keyword_analyzer.plot_keyword_wordcloud(
            os.path.join(output_dir, "keyword_wordcloud.png")
        )
    if config.output_control.plot_keyword_network:
        keyword_analyzer.plot_cooccurrence_network(
            os.path.join(output_dir, "keyword_cooccurrence.png"),
            min_frequency=config.keyword.min_frequency, 
            max_nodes=config.network.max_nodes
        )
    if config.output_control.plot_keyword_burst:
        keyword_analyzer.plot_burst_keywords(
            os.path.join(output_dir, "burst_keywords.png")
        )
    # Get clustering overview (New)
    clustering_results = keyword_analyzer.get_clustering_overview(min_frequency=config.keyword.min_frequency)
    
    # 6. 机构/国家分析
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 6. 机构/国家分析...")
    institution_analyzer = InstitutionAnalyzer(df)
    institution_analyzer.print_report()
    if config.output_control.plot_institution_bar:
        institution_analyzer.plot_top_institutions(
            os.path.join(output_dir, "top_institutions.png"), 
            top_n=config.analysis.top_n_institutions
        )
    if config.output_control.plot_country_bar:
        institution_analyzer.plot_top_countries(
            os.path.join(output_dir, "top_countries.png"), 
            top_n=config.analysis.top_n_countries
        )
    
    # 7. 引文分析（新增）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 7. 引文分析...")
    try:
        citation_analyzer = CitationAnalyzer(df)
        citation_analyzer.print_report()
        if config.output_control.plot_citation_dist:
            citation_analyzer.plot_citation_distribution(
                os.path.join(output_dir, "citation_distribution.png")
            )
        citation_analyzer.plot_top_cited_papers(
            os.path.join(output_dir, "top_cited_papers.png")
        )
        if config.output_control.plot_citation_trend:
            citation_analyzer.plot_citation_trend_by_year(
                os.path.join(output_dir, "citation_trend_by_year.png")
            )
    except DataValidationError as e:
        print(f"    引文分析跳过: {e.message}")
    except Exception as e:
        print(f"    引文分析出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 8. 突现检测（新增，使用Kleinberg算法）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 8. 突现关键词检测...")
    try:
        burst_detector = KleinbergBurstDetector(s=config.burst.s_param, gamma=config.burst.gamma_param)
        burst_df = burst_detector.detect_bursts(df, min_burst_length=config.burst.min_burst_length)
        if not burst_df.empty:
            print(f"    检测到 {len(burst_df)} 个突现关键词")
            burst_detector.plot_burst_timeline(
                burst_df,
                os.path.join(output_dir, "burst_timeline.png")
            )
            burst_detector.plot_burst_heatmap(
                df,
                os.path.join(output_dir, "burst_heatmap.png")
            )
        else:
            print("    未检测到突现关键词")
    except ImportError as e:
        print(f"    突现检测跳过: 缺少依赖库 - {str(e)}")
    except ValueError as e:
        print(f"    突现检测跳过: 数据验证错误 - {str(e)}")
    except Exception as e:
        print(f"    突现检测出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 9. Price指数分析（新增）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 9. Price指数与文献老化分析...")
    try:
        price_analyzer = PriceIndexAnalyzer(df)
        price_analyzer.print_report()
        price_analyzer.plot_price_index_timeline(
            os.path.join(output_dir, "price_index_timeline.png")
        )
        price_analyzer.plot_citation_age_distribution(
            os.path.join(output_dir, "citation_age_distribution.png")
        )
    except ValueError as e:
        print(f"    Price指数分析跳过: 数据不足 - {str(e)}")
    except Exception as e:
        print(f"    Price指数分析出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 10. 共被引分析（新增）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 10. 共被引分析...")
    try:
        cocitation_analyzer = CocitationAnalyzer(df)
        cocitation_analyzer.print_report()
        cocitation_analyzer.plot_cocitation_network(
            os.path.join(output_dir, "cocitation_network.png")
        )
        cocitation_analyzer.plot_cocitation_heatmap(
            os.path.join(output_dir, "cocitation_heatmap.png")
        )
    except DataValidationError as e:
        print(f"    共被引分析跳过: {e.message}")
    except ValueError as e:
        print(f"    共被引分析跳过: 数据不足 - {str(e)}")
    except Exception as e:
        print(f"    共被引分析出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 11. 时间切片分析（新增）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 11. 时间切片分析...")
    try:
        temporal_analyzer = TemporalSliceAnalyzer(df, thesaurus=thesaurus)
        # 创建时间切片（2个切片：早期和近期）
        temporal_analyzer.create_time_slices(slice_type='equal', n_slices=2)
        temporal_analyzer.print_report()
        temporal_analyzer.plot_keyword_evolution_heatmap(
            os.path.join(output_dir, "keyword_evolution_heatmap.png")
        )
        temporal_analyzer.plot_research_timeline(
            os.path.join(output_dir, "research_timeline.png")
        )
        temporal_analyzer.plot_emerging_themes(
            os.path.join(output_dir, "emerging_themes.png")
        )
    except ValueError as e:
        print(f"    时间切片分析跳过: 数据不足 - {str(e)}")
    except Exception as e:
        print(f"    时间切片分析出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 12. 文献耦合分析（新增）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 12. 文献耦合分析...")
    try:
        coupling_analyzer = BibliographicCouplingAnalyzer(df)
        coupling_report = coupling_analyzer.generate_summary_report()
        print(f"    文献总数: {coupling_report['total_papers']}")
        print(f"    耦合对数: {coupling_report['total_coupling_pairs']}")
        print(f"    网络密度: {coupling_report['network_density']:.4f}")
        coupling_analyzer.plot_coupling_heatmap(
            os.path.join(output_dir, "bibliographic_coupling_heatmap.png")
        )
        coupling_analyzer.plot_coupling_network(
            os.path.join(output_dir, "bibliographic_coupling_network.png")
        )
        coupling_analyzer.plot_coupling_distribution(
            os.path.join(output_dir, "coupling_distribution.png")
        )
    except ValueError as e:
        print(f"    文献耦合分析跳过: 数据不足 - {str(e)}")
    except Exception as e:
        print(f"    文献耦合分析出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 13. 密度图可视化（新增）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 13. 密度图可视化...")
    try:
        density_visualizer = DensityVisualizer(df)
        density_visualizer.plot_year_citation_density(
            os.path.join(output_dir, "year_citation_density.png")
        )
        density_visualizer.plot_author_productivity_density(
            os.path.join(output_dir, "author_productivity_density.png")
        )
        density_visualizer.plot_journal_impact_density(
            os.path.join(output_dir, "journal_impact_density.png")
        )
        density_visualizer.plot_keyword_temporal_density(
            os.path.join(output_dir, "keyword_temporal_density.png")
        )
    except ValueError as e:
        print(f"    密度图可视化跳过: 数据不足 - {str(e)}")
    except Exception as e:
        print(f"    密度图可视化出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # 14. 导出CSV数据
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 14. 导出CSV数据...")
    csv_path = os.path.join(output_dir, "bibliometric_data.csv")
    loader.save_to_csv(csv_path)
    
    # 15. 生成Markdown报告（新增）
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 15. 生成分析报告...")
    try:
        report_generator = ReportGenerator(output_dir)
        
        # 收集分析结果
        analysis_results = {
            'total_publications': len(df),
            'year_range': f"{df['year'].min()} - {df['year'].max()}",
            'unique_journals': df['journal'].nunique(),
            'figures': {
                '发文趋势': os.path.join(output_dir, "publication_trend.png"),
                '高产作者': os.path.join(output_dir, "top_authors.png"),
                '作者合作网络': os.path.join(output_dir, "author_collaboration.png"),
                '期刊分布': os.path.join(output_dir, "top_journals.png"),
                '关键词词云': os.path.join(output_dir, "keyword_wordcloud.png"),
                '关键词共现网络': os.path.join(output_dir, "keyword_cooccurrence.png"),
                '突现关键词': os.path.join(output_dir, "burst_keywords.png"),
                '机构分布': os.path.join(output_dir, "top_institutions.png"),
                'Price指数趋势': os.path.join(output_dir, "price_index_timeline.png"),
                '共被引网络': os.path.join(output_dir, "cocitation_network.png"),
                '关键词演进热力图': os.path.join(output_dir, "keyword_evolution_heatmap.png"),
                '研究时间线': os.path.join(output_dir, "research_timeline.png"),
                '新兴主题': os.path.join(output_dir, "emerging_themes.png"),
                '文献耦合热力图': os.path.join(output_dir, "bibliographic_coupling_heatmap.png"),
                '文献耦合网络': os.path.join(output_dir, "bibliographic_coupling_network.png"),
            },
            'keyword_clusters': clustering_results if 'clustering_results' in locals() else {}
        }
        
        # 生成报告
        report_path = os.path.join(output_dir, "bibliometric_report.md")
        report_generator.generate_markdown_report(
            report_path,
            title="文献计量学分析报告",
            metadata={
                '分析文献数': len(df),
                '数据文件': os.path.basename(bib_file),
                'summary': analysis_results
            }
        )
        print(f"    报告已生成: {report_path}")
    except ImportError as e:
        print(f"    报告生成跳过: 缺少依赖库 - {str(e)}")
    except ValueError as e:
        print(f"    报告生成跳过: 数据不足 - {str(e)}")
    except Exception as e:
        print(f"    报告生成出错: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*70)
    print("分析完成！")
    print(f"所有图表已保存到: {output_dir}")
    print(f"CSV数据已保存到: {csv_path}")
    print("="*70)
    return len(df)


def run_specific_analysis(bib_file: str, analysis_type: str, 
                          output_dir: str = "refs/plots",
                          thesaurus_path: Optional[str] = None) -> int:
    """
    运行特定类型的分析
    
    Args:
        bib_file: BibTeX文件路径
        analysis_type: 分析类型
        output_dir: 输出目录
        thesaurus_path: 词表文件路径
    
    Returns:
        处理的文献数量
    """
    create_output_directories(output_dir)
    
    # 优先使用传入的路径，其次使用配置文件的路径
    actual_thesaurus_path = thesaurus_path or get_config().data.thesaurus
    
    loader = BibDataLoader(bib_file, thesaurus_path=actual_thesaurus_path)
    df = loader.to_dataframe()
    print(f"加载完成: {len(df)} 篇文献")
    
    if analysis_type == "trend":
        print("\n运行发文趋势分析...")
        analyzer = PublicationTrendAnalyzer(df)
        analyzer.print_report()
        config = get_config()
        if config.output_control.plot_trend:
            analyzer.plot_yearly_publications(
                os.path.join(output_dir, "publication_trend.png"),
                start_year=config.trend.start_year, 
                end_year=config.trend.end_year
            )
        if config.trend.plot_growth_rate and config.output_control.plot_growth:
            analyzer.plot_growth_rate(
                os.path.join(output_dir, "growth_rate.png")
            )
    
    elif analysis_type == "author":
        print("\n运行作者分析...")
        analyzer = AuthorAnalyzer(df, enable_disambiguation=True)
        analyzer.print_report()
        
        # 保存作者-单位关联表
        author_affil_path = os.path.join(output_dir, "author_affiliations.csv")
        analyzer.save_author_affiliation_table(author_affil_path)
        
        config = get_config()
        if config.output_control.plot_author_bar:
            analyzer.plot_top_authors(
                os.path.join(output_dir, "top_authors.png"), 
                top_n=config.analysis.top_n_authors
            )
        if config.output_control.plot_author_network:
            analyzer.plot_collaboration_network(
                os.path.join(output_dir, "author_collaboration.png"),
                threshold=config.network.collaboration_threshold, 
                max_nodes=config.network.max_nodes
            )
        if config.output_control.plot_lotka:
            analyzer.plot_lotkas_law(
                os.path.join(output_dir, "lotkas_law.png")
            )
    
    elif analysis_type == "journal":
        print("\n运行期刊分析...")
        analyzer = JournalAnalyzer(df)
        analyzer.print_report()
        config = get_config()
        if config.output_control.plot_journal_bar:
            analyzer.plot_top_journals(
                os.path.join(output_dir, "top_journals.png"), 
                top_n=config.analysis.top_n_journals
            )
        if config.output_control.plot_journal_dist:
            analyzer.plot_journal_distribution(
                os.path.join(output_dir, "journal_distribution.png")
            )
    
    elif analysis_type == "keyword":
        print("\n运行关键词分析...")
        analyzer = KeywordAnalyzer(df)
        analyzer.print_report()
        config = get_config()
        if config.output_control.plot_keyword_bar:
            analyzer.plot_top_keywords(
                os.path.join(output_dir, "top_keywords.png"), 
                top_n=config.analysis.top_n_keywords
            )
        if config.output_control.plot_keyword_cloud:
            analyzer.plot_keyword_wordcloud(
                os.path.join(output_dir, "keyword_wordcloud.png")
            )
        if config.output_control.plot_keyword_network:
            analyzer.plot_cooccurrence_network(
                os.path.join(output_dir, "keyword_cooccurrence.png"),
                min_frequency=config.keyword.min_frequency, 
                max_nodes=config.network.max_nodes
            )
        if config.output_control.plot_keyword_burst:
            analyzer.plot_burst_keywords(
                os.path.join(output_dir, "burst_keywords.png")
            )
    
    elif analysis_type == "institution":
        print("\n运行机构/国家分析...")
        analyzer = InstitutionAnalyzer(df)
        analyzer.print_report()
        config = get_config()
        if config.output_control.plot_institution_bar:
            analyzer.plot_top_institutions(
                os.path.join(output_dir, "top_institutions.png"), 
                top_n=config.analysis.top_n_institutions
            )
        if config.output_control.plot_country_bar:
            analyzer.plot_top_countries(
                os.path.join(output_dir, "top_countries.png"), 
                top_n=config.analysis.top_n_countries
            )
    
    elif analysis_type == "citation":
        print("\n运行引文分析...")
        analyzer = CitationAnalyzer(df)
        analyzer.print_report()
        config = get_config()
        if config.output_control.plot_citation_dist:
            analyzer.plot_citation_distribution(
                os.path.join(output_dir, "citation_distribution.png")
            )
        analyzer.plot_top_cited_papers(
            os.path.join(output_dir, "top_cited_papers.png")
        )
    
    print(f"\n分析完成！图表已保存到: {output_dir}")
    return len(df)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="文献计量学分析工具 v2.0 - 支持发文趋势、作者、期刊、关键词、机构、引文等多维度分析"
    )
    parser.add_argument(
        "--bib", 
        help="输入的BibTeX文件路径 (默认: refs/scored_included.bib)"
    )
    parser.add_argument(
        "--output", 
        help="输出目录（图表保存位置） (默认: refs/plots)"
    )
    parser.add_argument(
        "--type", 
        choices=['all', 'trend', 'author', 'journal', 'keyword', 'institution', 'citation'],
        default='all', 
        help="分析类型 (新增: citation)"
    )
    parser.add_argument(
        "--thesaurus", 
        default=None, 
        help="Thesaurus JSON文件路径，用于关键词规范化"
    )
    
    parser.add_argument(
        "--config",
        required=True,
        help="配置文件路径 (必须指定, 例如: analysis_config.yaml)"
    )

    args = parser.parse_args()

    # 初始化配置
    configure_analysis(args.config)

    input_path = args.bib
    output_path = args.output

    # Defaults
    if not input_path:
         input_path = get_config().data.input_bib or "refs/scored_included.bib"
    if not output_path:
         output_path = get_config().data.output_dir or "refs/plots"

    if not os.path.exists(input_path):
        print(f"错误: 找不到文件 {input_path}")
        print(f"请检查 analysis_config.yaml 配置或通过 --bib 参数指定。")
        sys.exit(1)

    # 确保目录存在
    create_output_directories(output_path)

    # 设置日志记录器
    report_file = os.path.join(output_path, "analysis_report.txt")
    sys.stdout = DualLogger(report_file)
    
    total_refs = 0
    csv_path = None  # 初始化 csv_path
    try:
        print(f"--- 报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
        print(f"--- 输出文件: {report_file} ---")
        print(f"--- 分析类型: {args.type} ---")

        if args.type == 'all':
            total_refs = run_full_analysis(input_path, output_path, args.thesaurus)
        else:
            total_refs = run_specific_analysis(input_path, args.type, output_path, args.thesaurus)

    except Exception as e:
        print(f"\n错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        # 确保日志文件被关闭
        if isinstance(sys.stdout, DualLogger):
            sys.stdout.close()
            sys.stdout = sys.stdout.terminal  # 恢复原始stdout


if __name__ == "__main__":
    main()
