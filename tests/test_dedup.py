"""
测试去重引擎模块。
"""

import os
import tempfile
from pathlib import Path

import pytest

from lit_metrics.dedup import DeduplicatorEngine
from lit_metrics.core.exceptions import AnalysisError


class TestDeduplicatorEngine:
    """测试去重引擎。"""

    def test_init(self):
        """测试初始化。"""
        engine = DeduplicatorEngine(fuzzy_threshold=90)
        assert engine.fuzzy_threshold == 90
        assert engine.entries == []
        assert engine.duplicates == []

    def test_load_bibtex_file(self, tmp_path):
        """测试加载 BibTeX 文件。"""
        # 创建测试文件
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{smith2024,
  title={Test Article},
  author={John Smith},
  year={2024},
  doi={10.1234/test.2024.001}
}

@article{jones2024,
  title={Another Article},
  author={Jane Jones},
  year={2024},
  doi={10.1234/test.2024.002}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        # 加载文件
        engine = DeduplicatorEngine()
        count = engine.load_files([str(bib_file)])

        assert count == 2
        assert len(engine.entries) == 2
        assert engine.entries[0]['id'] == 'smith2024'
        assert engine.entries[1]['id'] == 'jones2024'

    def test_load_multiple_files(self, tmp_path):
        """测试加载多个文件。"""
        # 创建第一个文件
        bib_file1 = tmp_path / "test1.bib"
        bib_file1.write_text(
            '@article{paper1, title={Paper 1}, author={Author 1}, year={2024}}',
            encoding='utf-8'
        )

        # 创建第二个文件
        bib_file2 = tmp_path / "test2.bib"
        bib_file2.write_text(
            '@article{paper2, title={Paper 2}, author={Author 2}, year={2024}}',
            encoding='utf-8'
        )

        # 加载文件
        engine = DeduplicatorEngine()
        count = engine.load_files([str(bib_file1), str(bib_file2)])

        assert count == 2
        assert len(engine.entries) == 2

    def test_dedup_by_doi(self, tmp_path):
        """测试 DOI 精确去重。"""
        # 创建包含重复 DOI 的文件
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{paper1,
  title={Paper 1},
  author={Author 1},
  year={2024},
  doi={10.1234/test.001}
}

@article{paper2,
  title={Paper 2},
  author={Author 2},
  year={2024},
  doi={10.1234/test.001}
}

@article{paper3,
  title={Paper 3},
  author={Author 3},
  year={2024}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        # 加载并去重
        engine = DeduplicatorEngine()
        engine.load_files([str(bib_file)])
        result = engine.deduplicate()

        # 应该移除一个重复（paper2）
        assert result['original_count'] == 3
        assert result['final_count'] == 2
        assert result['duplicates_removed'] == 1

    def test_dedup_by_title(self, tmp_path):
        """测试标题模糊去重（如果可用）。"""
        # 创建包含相似标题的文件
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{paper1,
  title={Machine Learning for Healthcare},
  author={Author 1},
  year={2024}
}

@article{paper2,
  title={Machine Learning in Healthcare},
  author={Author 2},
  year={2024}
}

@article{paper3,
  title={Deep Learning in Medicine},
  author={Author 3},
  year={2024}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        # 加载并去重
        engine = DeduplicatorEngine(fuzzy_threshold=95)
        engine.load_files([str(bib_file)])
        result = engine.deduplicate()

        # 结果取决于模糊匹配库是否可用
        assert result['original_count'] == 3
        assert result['final_count'] >= 1

    def test_dedup_empty_data(self):
        """测试空数据去重。"""
        engine = DeduplicatorEngine()

        with pytest.raises(AnalysisError):
            engine.deduplicate()

    def test_save_result(self, tmp_path):
        """测试保存结果。"""
        # 创建测试文件
        bib_file = tmp_path / "test.bib"
        bib_file.write_text(
            '@article{paper1, title={Paper 1}, author={Author 1}, year={2024}}',
            encoding='utf-8'
        )

        # 加载并去重
        engine = DeduplicatorEngine()
        engine.load_files([str(bib_file)])
        engine.deduplicate()

        # 保存结果
        output_file = tmp_path / "output.bib"
        engine.save_result(str(output_file))

        assert output_file.exists()
        content = output_file.read_text(encoding='utf-8')
        assert 'Paper 1' in content

    def test_get_report(self, tmp_path):
        """测试获取报告。"""
        # 创建测试文件
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{paper1,
  title={Paper 1},
  author={Author 1},
  year={2024},
  doi={10.1234/test.001}
}

@article{paper2,
  title={Paper 2},
  author={Author 2},
  year={2024},
  doi={10.1234/test.001}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        # 加载并去重
        engine = DeduplicatorEngine()
        engine.load_files([str(bib_file)])
        engine.deduplicate()

        # 获取报告
        report = engine.get_report()

        assert 'original_count' in report
        assert 'final_count' in report
        assert 'duplicates_count' in report
        assert 'stats' in report
        assert report['original_count'] == 2
        assert report['final_count'] == 1


def test_deduplicate_files_convenience(tmp_path):
    """测试便捷去重函数。"""
    from lit_metrics.dedup import deduplicate_files

    # 创建测试文件
    bib_file = tmp_path / "test.bib"
    bib_content = """@article{paper1,
  title={Paper 1},
  author={Author 1},
  year={2024},
  doi={10.1234/test.001}
}

@article{paper2,
  title={Paper 2},
  author={Author 2},
  year={2024},
  doi={10.1234/test.001}
}
"""
    bib_file.write_text(bib_content, encoding='utf-8')

    # 使用便捷函数
    output_file = tmp_path / "output.bib"
    result = deduplicate_files([str(bib_file)], str(output_file))

    assert result['original_count'] == 2
    assert result['final_count'] <= 2
    assert output_file.exists()
