"""
测试筛选引擎模块。
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from lit_metrics.screening import ScreeningEngine
from lit_metrics.core.llm.manager import LLMManager


class TestScreeningEngine:
    """测试筛选引擎。"""

    def test_init(self):
        """测试初始化。"""
        engine = ScreeningEngine(
            topic="机器学习",
            objective="分析机器学习文献",
            criteria=["包含实验", "有数据支持"]
        )

        assert engine.topic == "机器学习"
        assert engine.objective == "分析机器学习文献"
        assert engine.criteria == ["包含实验", "有数据支持"]
        assert engine.entries == []
        assert engine.results == []
        assert engine.progress['total'] == 0

    def test_load_bibtex(self, tmp_path):
        """测试加载 BibTeX 文件。"""
        # 创建测试文件
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{smith2024,
  title={Machine Learning in Healthcare},
  author={John Smith},
  year={2024},
  abstract={This paper applies ML to healthcare data.},
  journal={Journal of AI},
  doi={10.1234/test.2024.001}
}

@article{jones2024,
  title={Deep Learning for Image Recognition},
  author={Jane Jones},
  year={2024},
  abstract={Uses CNN for image classification.},
  journal={CVPR},
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        # 加载文件
        engine = ScreeningEngine(topic="机器学习")
        count = engine.load_bibtex(str(bib_file))

        assert count == 2
        assert len(engine.entries) == 2
        assert engine.entries[0]['title'] == "Machine Learning in Healthcare"
        assert engine.entries[0]['decision'] == 'undecided'
        assert engine.progress['total'] == 2

    @patch('lit_metrics.screening.engine.LLMManager')
    def test_screen_batch(self, mock_llm_manager_class, tmp_path):
        """测试批量筛选。"""
        # 创建测试文件
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{paper1,
  title={Machine Learning in Healthcare},
  author={Author 1},
  year={2024},
  abstract={Applies ML to healthcare.}
}

@article{paper2,
  title={Traditional Statistics},
  author={Author 2},
  year={2024},
  abstract={Uses classical statistical methods.}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        # 加载文件
        engine = ScreeningEngine(topic="机器学习")
        engine.load_bibtex(str(bib_file))

        # Mock LLM 响应
        mock_llm_manager = MagicMock()
        mock_llm_manager.call_llm.return_value = (
            {
                'choices': [{
                    'message': {
                        'content': '''{"papers": [
                            {"id": "paper1", "decision": "include", "confidence": 0.9, "rationale": "About ML"},
                            {"id": "paper2", "decision": "exclude", "confidence": 0.8, "rationale": "Not about ML"}
                        ]}'''
                    }
                }]
            },
            "provider",
            "model"
        )

        # 执行筛选
        entry_ids = ["paper1", "paper2"]
        results = engine.screen_batch(entry_ids, mock_llm_manager, batch_size=10)

        assert len(results) == 2
        assert results[0]['decision'] == 'include'
        assert results[1]['decision'] == 'exclude'
        assert engine.progress['processed'] == 2

    def test_build_system_prompt(self):
        """测试构建系统提示词。"""
        engine = ScreeningEngine(
            topic="机器学习",
            objective="分析 ML 文献",
            criteria=["有实验", "有数据"]
        )

        prompt = engine._build_system_prompt()

        assert "机器学习" in prompt
        assert "分析 ML 文献" in prompt
        assert "有实验" in prompt
        assert "有数据" in prompt
        assert "include|exclude|uncertain" in prompt

    def test_build_user_prompt_template(self):
        """测试构建用户提示词模板。"""
        engine = ScreeningEngine(topic="测试")
        template = engine._build_user_prompt_template()

        assert "{papers}" in template
        assert "评估" in template

    def test_format_batch_for_llm(self):
        """测试格式化批次数据。"""
        engine = ScreeningEngine(topic="测试")
        batch = [
            {
                'id': 'paper1',
                'title': 'Test Paper',
                'author': 'Author 1',
                'abstract': 'This is a test abstract.'
            }
        ]

        formatted = engine._format_batch_for_llm(batch)

        assert 'paper1' in formatted
        assert 'Test Paper' in formatted
        assert 'Author 1' in formatted
        assert 'This is a test abstract.' in formatted

    def test_parse_llm_response_valid(self):
        """测试解析有效的 LLM 响应。"""
        engine = ScreeningEngine(topic="测试")
        batch = [{'id': 'paper1'}]

        response = {
            'choices': [{
                'message': {
                    'content': '''{"papers": [
                        {"id": "paper1", "decision": "include", "confidence": 0.9, "rationale": "Good"}
                    ]}'''
                }
            }]
        }

        results = engine._parse_llm_response(response, batch)

        assert len(results) == 1
        assert results[0]['id'] == 'paper1'
        assert results[0]['decision'] == 'include'
        assert results[0]['confidence'] == 0.9

    def test_parse_llm_response_invalid(self):
        """测试解析无效的 LLM 响应。"""
        engine = ScreeningEngine(topic="测试")
        batch = [{'id': 'paper1'}]

        response = {
            'choices': [{
                'message': {
                    'content': 'invalid json'
                }
            }]
        }

        results = engine._parse_llm_response(response, batch)

        assert len(results) == 1
        assert results[0]['decision'] == 'uncertain'
        assert results[0]['rationale'] == '解析失败'

    def test_get_progress(self):
        """测试获取进度。"""
        engine = ScreeningEngine(topic="测试")

        progress = engine.get_progress()

        assert 'total' in progress
        assert 'processed' in progress
        assert 'included' in progress
        assert 'excluded' in progress
        assert 'uncertain' in progress

    def test_export_results_csv(self, tmp_path):
        """测试导出结果到 CSV。"""
        # 创建测试数据
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{paper1,
  title={Test Paper},
  author={Author 1},
  year={2024},
  journal={Test Journal}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        engine = ScreeningEngine(topic="测试")
        engine.load_bibtex(str(bib_file))
        engine.entries[0]['decision'] = 'include'
        engine.entries[0]['confidence'] = 0.9
        engine.entries[0]['rationale'] = 'Good paper'

        # 导出
        output_file = tmp_path / "output.csv"
        engine.export_results(str(output_file), format="csv")

        assert output_file.exists()
        content = output_file.read_text(encoding='utf-8-sig')
        assert 'Test Paper' in content
        assert 'include' in content

    def test_export_results_excel(self, tmp_path):
        """测试导出结果到 Excel。"""
        # 创建测试数据
        bib_file = tmp_path / "test.bib"
        bib_content = """@article{paper1,
  title={Test Paper},
  author={Author 1},
  year={2024},
  journal={Test Journal}
}
"""
        bib_file.write_text(bib_content, encoding='utf-8')

        engine = ScreeningEngine(topic="测试")
        engine.load_bibtex(str(bib_file))

        # 导出
        output_file = tmp_path / "output.xlsx"
        engine.export_results(str(output_file), format="excel")

        assert output_file.exists()


@patch('lit_metrics.screening.engine.LLMManager')
def test_screen_papers_convenience(mock_llm_manager_class, tmp_path):
    """测试便捷筛选函数。"""
    from lit_metrics.screening import screen_papers

    # 创建测试文件
    bib_file = tmp_path / "test.bib"
    bib_content = """@article{paper1,
  title={Machine Learning Paper},
  author={Author 1},
  year={2024},
  abstract={About ML.}
}

@article{paper2,
  title={Statistics Paper},
  author={Author 2},
  year={2024},
  abstract={About statistics.}
}
"""
    bib_file.write_text(bib_content, encoding='utf-8')

    # Mock LLM
    mock_llm_manager = MagicMock()
    mock_llm_manager.call_llm.return_value = (
        {
            'choices': [{
                'message': {
                    'content': '{"papers": []}'
                }
            }]
        },
        "provider",
        "model"
    )

    # 调用便捷函数
    output_file = tmp_path / "output.csv"
    progress = screen_papers(
        input_path=str(bib_file),
        output_path=str(output_file),
        topic="机器学习",
        llm_manager=mock_llm_manager
    )

    assert 'total' in progress
    assert 'processed' in progress
    assert output_file.exists()
