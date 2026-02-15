"""
测试基础统计分析模块。
"""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from lit_metrics.analysis.stats import BasicAnalyzer, analyze_file


class TestBasicAnalyzer:
    """测试基础分析器。"""

    def test_init(self):
        """测试初始化。"""
        analyzer = BasicAnalyzer()
        assert analyzer.df is None

    def test_load_csv(self, tmp_path):
        """测试加载 CSV 文件。"""
        # 创建测试文件
        csv_file = tmp_path / "test.csv"
        csv_content = """id,title,author,year,doi,journal,abstract,decision
paper1,Machine Learning,Author 1,2024,10.1234/test.001,Journal 1,Abstract 1,include
paper2,Deep Learning,Author 2,2023,10.1234/test.002,Journal 2,Abstract 2,exclude
"""
        csv_file.write_text(csv_content, encoding='utf-8')

        # 加载
        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))

        assert analyzer.df is not None
        assert len(analyzer.df) == 2
        assert 'title' in analyzer.df.columns
        assert analyzer.df['title'].tolist() == ['Machine Learning', 'Deep Learning']

    def test_load_bibtex(self, tmp_path):
        """测试加载 BibTeX 文件。"""
        # 创建测试文件
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{paper1,
  title={Machine Learning},
  author={Author 1},
  year={2024},
  doi={10.1234/test.001},
  journal={Journal 1},
  abstract={Abstract 1}
}

@article{paper2,
  title={Deep Learning},
  author={Author 2},
  year={2023},
  doi={10.1234/test.002},
  journal={Journal 2},
  abstract={Abstract 2}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        # 加载
        analyzer = BasicAnalyzer()
        analyzer.load_bibtex(str(bib_file))

        assert analyzer.df is not None
        assert len(analyzer.df) == 2
        assert analyzer.df['title'].tolist() == ['Machine Learning', 'Deep Learning']

    def test_get_basic_stats(self, tmp_path):
        """测试获取基础统计。"""
        # 创建测试数据
        csv_file = tmp_path / "test.csv"
        csv_content = """id,title,author,year,doi,journal,type,abstract,decision
paper1,Machine Learning,Author 1,2024,10.1234/test.001,Journal 1,article,Abstract 1,include
paper2,Deep Learning,Author 2,2023,10.1234/test.002,Journal 2,article,Abstract 2,exclude
paper3,Neural Networks,Author 3,2024,,Journal 3,inproceedings,Abstract 3,uncertain
"""
        csv_file.write_text(csv_content, encoding='utf-8')

        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))
        stats = analyzer.get_basic_stats()

        assert stats['total'] == 3
        assert 'years' in stats
        assert 'types' in stats
        assert stats['has_doi'] == 2
        assert stats['years'] == {2023: 1, 2024: 2}
        assert stats['types']['article'] == 2

    def test_get_basic_stats_empty(self):
        """测试空数据的统计。"""
        analyzer = BasicAnalyzer()
        stats = analyzer.get_basic_stats()

        assert stats == {}

    def test_get_year_distribution(self, tmp_path):
        """测试年份分布。"""
        # 创建测试数据（包含非标准年份数据）
        csv_file = tmp_path / "test.csv"
        csv_content = """id,title,year
paper1,Paper 1,2024
paper2,Paper 2,2023
paper3,Paper 3,2024
paper4,Paper 4,2022
"""
        csv_file.write_text(csv_content, encoding='utf-8')

        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))
        years = analyzer._get_year_distribution()

        assert years == {2022: 1, 2023: 1, 2024: 2}

    def test_get_type_distribution(self, tmp_path):
        """测试类型分布。"""
        # 创建测试数据
        csv_file = tmp_path / "test.csv"
        csv_content = """id,title,type
paper1,Paper 1,article
paper2,Paper 2,article
paper3,Paper 3,inproceedings
paper4,Paper 4,article
"""
        csv_file.write_text(csv_content, encoding='utf-8')

        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))
        types = analyzer._get_type_distribution()

        assert types['article'] == 3
        assert types['inproceedings'] == 1

    def test_get_top_items(self, tmp_path):
        """测试获取前 N 项。"""
        # 创建测试数据
        csv_file = tmp_path / "test.csv"
        csv_content = """id,title,author,journal
paper1,Paper 1,Author 1,Journal 1
paper2,Paper 2,Author 2,Journal 2
paper3,Paper 3,Author 1,Journal 1
paper4,Paper 4,Author 3,Journal 3
"""
        csv_file.write_text(csv_content, encoding='utf-8')

        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))

        # 测试作者（返回的是 Series，index 是作者名，values 是计数）
        top_authors = analyzer.get_top_items('author', n=2)
        assert len(top_authors) == 2
        assert top_authors.index[0] == 'Author 1'
        assert top_authors.iloc[0] == 2  # Author 1 出现 2 次

        # 测试期刊
        top_journals = analyzer.get_top_items('journal', n=2)
        assert len(top_journals) == 2
        assert top_journals.index[0] == 'Journal 1'
        assert top_journals.iloc[0] == 2  # Journal 1 出现 2 次

    def test_get_top_items_invalid_column(self, tmp_path):
        """测试获取不存在的列。"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("id,title\npaper1,Paper 1", encoding='utf-8')

        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))
        result = analyzer.get_top_items('nonexistent', n=10)

        assert result.empty

    def test_filter_by_decision(self, tmp_path):
        """测试按决策过滤。"""
        # 创建测试数据
        csv_file = tmp_path / "test.csv"
        csv_content = """id,title,decision
paper1,Paper 1,include
paper2,Paper 2,exclude
paper3,Paper 3,include
paper4,Paper 4,uncertain
"""
        csv_file.write_text(csv_content, encoding='utf-8')

        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))

        # 测试 include
        included = analyzer.filter_by_decision('include')
        assert len(included) == 2

        # 测试 exclude
        excluded = analyzer.filter_by_decision('exclude')
        assert len(excluded) == 1

        # 测试 uncertain
        uncertain = analyzer.filter_by_decision('uncertain')
        assert len(uncertain) == 1

    def test_filter_by_decision_no_column(self, tmp_path):
        """测试没有 decision 列的过滤。"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("id,title\npaper1,Paper 1", encoding='utf-8')

        analyzer = BasicAnalyzer()
        analyzer.load_csv(str(csv_file))
        result = analyzer.filter_by_decision('include')

        assert result.empty


def test_analyze_file_csv(tmp_path):
    """测试便捷函数分析 CSV。"""
    csv_file = tmp_path / "test.csv"
    csv_content = """id,title,author,year,doi,journal,type
paper1,Machine Learning,Author 1,2024,10.1234/test.001,Journal 1,article
paper2,Deep Learning,Author 2,2023,10.1234/test.002,Journal 2,article
"""
    csv_file.write_text(csv_content, encoding='utf-8')

    stats = analyze_file(str(csv_file))

    assert stats['total'] == 2
    assert 'years' in stats
    assert 'types' in stats


def test_analyze_file_bibtex(tmp_path):
    """测试便捷函数分析 BibTeX。"""
    bib_file = tmp_path / "test.bib"
    bib_content = """@article{paper1,
  title={Machine Learning},
  author={Author 1},
  year={2024},
  doi={10.1234/test.001},
  journal={Journal 1}
}

@article{paper2,
  title={Deep Learning},
  author={Author 2},
  year={2023},
  doi={10.1234/test.002},
  journal={Journal 2}
}
"""
    bib_file.write_text(bib_content, encoding='utf-8')

    stats = analyze_file(str(bib_file))

    assert stats['total'] == 2
    assert 'years' in stats


def test_analyze_file_unsupported(tmp_path):
    """测试不支持的文件格式。"""
    file = tmp_path / "test.txt"
    file.write_text("some content")

    with pytest.raises(ValueError, match="不支持的文件格式"):
        analyze_file(str(file))
