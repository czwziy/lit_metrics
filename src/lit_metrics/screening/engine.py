"""
AI 辅助筛选引擎（Screening Engine）

从 screen-bib 提取的核心业务逻辑，提供：
- LLM 批量筛选
- 进度跟踪和断点续传
- 结果导出
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from lit_metrics.core.logging import LoggerMixin
from lit_metrics.core.llm.manager import LLMManager
from lit_metrics.core.exceptions import AnalysisError


class ScreeningEngine(LoggerMixin):
    """
    AI 辅助筛选引擎。

    功能：
    1. 加载 BibTeX 文件
    2. 批量 LLM 筛选
    3. 进度跟踪
    4. 结果导出
    """

    def __init__(self, topic: str, objective: str = "", criteria: List[str] = None):
        """
        初始化筛选引擎。

        Args:
            topic: 研究主题
            objective: 研究目标
            criteria: 筛选标准列表
        """
        super().__init__()
        self.topic = topic
        self.objective = objective
        self.criteria = criteria or []
        self.entries: List[Dict] = []
        self.results: List[Dict] = []
        self.progress: Dict[str, Any] = {
            'total': 0,
            'processed': 0,
            'included': 0,
            'excluded': 0,
            'uncertain': 0
        }

    def load_bibtex(self, file_path: str) -> int:
        """
        加载 BibTeX 文件。

        Args:
            file_path: BibTeX 文件路径

        Returns:
            加载的文献数量
        """
        self.logger.info(f"加载文件: {file_path}")

        try:
            import bibtexparser
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            bib_database = bibtexparser.loads(content)

            self.entries = []
            for entry in bib_database.entries:
                # 兼容新旧版本的 bibtexparser
                if isinstance(entry, dict):
                    # 新版本：字典格式
                    self.entries.append({
                        'id': entry.get('ID', ''),
                        'title': entry.get('title', ''),
                        'author': entry.get('author', ''),
                        'year': entry.get('year', ''),
                        'abstract': entry.get('abstract', ''),
                        'journal': entry.get('journal', ''),
                        'doi': entry.get('doi', ''),
                        'decision': 'undecided',
                        'confidence': 0.0,
                        'rationale': ''
                    })
                else:
                    # 旧版本：对象格式
                    self.entries.append({
                        'id': entry.key,
                        'title': entry.fields.get('title', ''),
                        'author': entry.fields.get('author', ''),
                        'year': entry.fields.get('year', ''),
                        'abstract': entry.fields.get('abstract', ''),
                        'journal': entry.fields.get('journal', ''),
                        'doi': entry.fields.get('doi', ''),
                        'decision': 'undecided',
                        'confidence': 0.0,
                        'rationale': ''
                    })

            self.progress['total'] = len(self.entries)
            self.logger.info(f"加载了 {len(self.entries)} 条文献")

            return len(self.entries)

        except Exception as e:
            raise AnalysisError(f"加载 BibTeX 文件失败: {e}")

    def screen_batch(
        self,
        entry_ids: List[str],
        llm_manager: LLMManager,
        batch_size: int = 10,
        prompt_template: Optional[str] = None
    ) -> List[Dict]:
        """
        批量筛选文献。

        Args:
            entry_ids: 要筛选的文献 ID 列表
            llm_manager: LLM 管理器
            batch_size: 批处理大小
            prompt_template: 自定义筛选模板

        Returns:
            筛选结果列表
        """
        self.logger.info(f"开始筛选 {len(entry_ids)} 条文献...")

        # 获取要筛选的条目
        entries_to_screen = [
            e for e in self.entries
            if e.get('id') in entry_ids
        ]

        # 使用默认或自定义提示词
        system_prompt = self._build_system_prompt()
        user_prompt_template = prompt_template or self._build_user_prompt_template()

        # 批量调用 LLM
        results = []
        for i in range(0, len(entries_to_screen), batch_size):
            batch = entries_to_screen[i:i+batch_size]

            # 构建 LLM 请求
            user_content = self._format_batch_for_llm(batch)

            try:
                response, provider, model = llm_manager.call_llm(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content}
                    ],
                    temperature=0.0,
                    use_cache=True
                )

                # 解析响应
                batch_results = self._parse_llm_response(response, batch)

                results.extend(batch_results)

                # 更新进度
                self.progress['processed'] += len(batch)

            except Exception as e:
                self.logger.error(f"批处理失败: {e}")
                # 失败的条目标记为不确定
                for entry in batch:
                    results.append({
                        'id': entry.get('id'),
                        'decision': 'uncertain',
                        'confidence': 0.0,
                        'rationale': f"处理失败: {str(e)}"
                    })

        self.logger.info(f"筛选完成: {len(results)} 条结果")
        return results

    def _build_system_prompt(self) -> str:
        """构建系统提示词。"""
        return f"""你是一个专业的文献筛选专家，需要根据以下研究主题筛选文献：

**研究主题**: {self.topic}
**研究目标**: {self.objective}
**筛选标准**: {', '.join(self.criteria) if self.criteria else '无'}

请对每条文献进行判断，返回 JSON 格式：
{{
  "papers": [
    {{
      "id": "文献ID",
      "decision": "include|exclude|uncertain",
      "confidence": 0.0-1.0,
      "rationale": "简短理由"
    }}
  ]
}}
"""

    def _build_user_prompt_template(self) -> str:
        """构建用户提示词模板。"""
        return """请评估以下文献是否符合研究主题：

{{papers}}

请返回 JSON 格式的评估结果。"""

    def _format_batch_for_llm(self, batch: List[Dict]) -> str:
        """格式化批次数据为 LLM 输入。"""
        papers_text = []
        for entry in batch:
            papers_text.append(f"""
ID: {entry.get('id')}
标题: {entry.get('title')}
作者: {entry.get('author')}
摘要: {entry.get('abstract', '无')[:500]}...
""")
        return "\n".join(papers_text)

    def _parse_llm_response(self, response: Dict, batch: List[Dict]) -> List[Dict]:
        """解析 LLM 响应。"""
        try:
            content = response['choices'][0]['message']['content']
            result = json.loads(content)

            if 'papers' in result:
                return result['papers']
            elif isinstance(result, list):
                return result
            else:
                # 尝试找到列表
                for v in result.values():
                    if isinstance(v, list):
                        return v

        except Exception as e:
            self.logger.error(f"解析 LLM 响应失败: {e}")

        # 失败时返回不确定结果
        return [{
            'id': entry.get('id'),
            'decision': 'uncertain',
            'confidence': 0.0,
            'rationale': "解析失败"
        } for entry in batch]

    def get_progress(self) -> Dict[str, Any]:
        """获取筛选进度。"""
        return self.progress.copy()

    def export_results(self, output_path: str, format: str = "csv") -> None:
        """
        导出筛选结果。

        Args:
            output_path: 输出文件路径
            format: 输出格式 (csv 或 excel)
        """
        import pandas as pd

        # 准备数据
        data = []
        for entry in self.entries:
            data.append({
                'ID': entry.get('id'),
                'Title': entry.get('title'),
                'Author': entry.get('author'),
                'Year': entry.get('year'),
                'Journal': entry.get('journal'),
                'Decision': entry.get('decision', 'undecided'),
                'Confidence': entry.get('confidence', 0.0),
                'Rationale': entry.get('rationale', '')
            })

        df = pd.DataFrame(data)

        # 保存
        if format == "csv":
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
        elif format == "excel":
            df.to_excel(output_path, index=False)
        else:
            raise ValueError(f"不支持的格式: {format}")

        self.logger.info(f"已导出结果到: {output_path}")


# 便捷函数
def screen_papers(
    input_path: str,
    output_path: str,
    topic: str,
    llm_manager: LLMManager,
    entry_ids: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    便捷的筛选函数。

    Args:
        input_path: 输入 BibTeX 文件路径
        output_path: 输出文件路径
        topic: 研究主题
        llm_manager: LLM 管理器
        entry_ids: 要筛选的文献 ID（None = 全部）

    Returns:
        筛选结果
    """
    engine = ScreeningEngine(topic=topic)

    # 加载文件
    engine.load_bibtex(input_path)

    # 获取要筛选的 ID
    if entry_ids is None:
        entry_ids = [e.get('id') for e in engine.entries]

    # 筛选
    results = engine.screen_batch(entry_ids, llm_manager)

    # 更新结果
    for result in results:
        for entry in engine.entries:
            if entry.get('id') == result.get('id'):
                entry.update(result)
                break

    # 统计
    decisions = [r.get('decision') for r in results]
    engine.progress['included'] = decisions.count('include')
    engine.progress['excluded'] = decisions.count('exclude')
    engine.progress['uncertain'] = decisions.count('uncertain')

    # 导出
    engine.export_results(output_path)

    return engine.get_progress()
