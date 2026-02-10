import yaml
import os
from dataclasses import dataclass, field
from typing import List, Optional, Union, Dict


@dataclass
class ScreeningConfig:
    # File Paths (文件路径)
    input_file: str = "refs/references.bib"
    output_file: str = "refs/screening_results.xlsx"

    # Research Context (研究背景)
    topic: str = "Example Topic"
    objective: str = "Example Objective"
    criterion: List[str] = field(default_factory=list)

    # Execution Mode (执行模式)
    mode: str = "single"  # 'single' or 'multi'

    # Providers: Can be a list of strings (names) OR list of dicts ({name: "x", model: "y"})
    providers: List[Union[str, Dict[str, str]]] = field(default_factory=list)

    # Performance (性能与批处理)
    max_workers: int = 5
    batch_size: int = 10  # 多少文献处理完后写入一次断点记录文件
    inference_batch_size: int = 10  # 每次LLM请求处理的文献数量
    max_tokens: int = 4096  # LLM 生成最大长度
    custom_prompt: str = None  # 自定义分析指令
    enable_cache: bool = True  # 是否启用本地缓存
    language: str = "Chinese"  # 输出语言 (Chinese/English)

    @classmethod
    def load(cls, path: str) -> "ScreeningConfig":
        if not os.path.exists(path):
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        return cls(**data)

    def save(self, path: str):
        # Normalize paths for YAML safety (Window backslash escape issues)
        safe_input = self.input_file.replace("\\", "/")
        safe_output = self.output_file.replace("\\", "/")

        with open(path, "w", encoding="utf-8") as f:
            f.write("# Screen-Bib 配置文件\n\n")

            f.write("# [Input/Output] 文件路径配置\n")
            f.write("# input_file: 待筛选的BibTeX文件路径\n")
            f.write(f'input_file: "{safe_input}"\n')
            f.write("# output_file: 最终生成的Excel报表路径\n")
            f.write(f'output_file: "{safe_output}"\n\n')

            f.write("# [Context] 研究背景\n")
            f.write("# topic: 研究主题\n")
            f.write(f'topic: "{self.topic}"\n')
            f.write("# objective: 研究目的\n")
            f.write(f'objective: "{self.objective}"\n')
            f.write("# criterion: 上下文关键词（辅助AI理解）\n")
            f.write("criterion:\n")
            for kw in self.criterion:
                f.write(f'  - "{kw}"\n')
            if not self.criterion:
                f.write('  # - "关键词示例1"\n')
            f.write("\n")

            f.write("# [Execution] 执行模式\n")
            f.write(
                "# mode: 'single' (轮询模式，省钱/高吞吐) 或 'multi' (全量模式，所有配置的模型都必须打分)\n"
            )
            f.write(f'mode: "{self.mode}"\n')

            f.write("# providers: 指定使用的模型列表。\n")
            f.write("# 格式1 (推荐): 指定名称和模型，防止同名冲突\n")
            f.write('#   - name: "智谱清言"\n')
            f.write('#     model: "glm-4.7-flash"\n')
            f.write("# 格式2 (简写): 仅指定名称 (若有重名可能指代不明)\n")
            f.write('#   - "智谱清言"\n')

            f.write("providers:\n")
            for p in self.providers:
                if isinstance(p, dict):
                    f.write(f"  - name: \"{p.get('name')}\"\n")
                    if p.get("model"):
                        f.write(f"    model: \"{p.get('model')}\"\n")
                else:
                    f.write(f'  - "{p}"\n')

            if not self.providers:
                pass  # User will fill

            f.write("\n")

            f.write("# [Performance] 性能与控制\n")
            f.write("# max_workers: 并发线程数（建议 3-10）\n")
            f.write(f"max_workers: {self.max_workers}\n")
            f.write(
                "# batch_size: 进度保存频率（每处理 N 篇文献写入一次进度文件，也是日志打印频率）\n"
            )
            f.write(f"batch_size: {self.batch_size}\n")
            f.write(
                "# inference_batch_size: 批量推理大小（单次 LLM 请求同时评估 N 篇文献，建议 5-10）\n"
            )
            f.write(f"inference_batch_size: {self.inference_batch_size}\n")
            f.write(
                "# max_tokens: LLM 生成的最大 Token 数（防止截断，建议 4096 或 8192）\n"
            )
            f.write(f"max_tokens: {self.max_tokens}\n")
            if self.custom_prompt:
                f.write(f'custom_prompt: "{self.custom_prompt}"\n')
            else:
                f.write(
                    "# custom_prompt: 自定义额外分析任务（可选），例如：'请判断：护士主导/护士参与/未提及'\n"
                )
                f.write('# custom_prompt: ""\n')
            f.write(
                "# enable_cache: 是否启用本地磁盘缓存（推荐开启，节省费用）。缓存文件将保存在输出目录的 .cache 子目录中。\n"
            )
            f.write(f"enable_cache: {str(self.enable_cache).lower()}\n")
            f.write("# language: 输出结果的语言 (Chinese/English)\n")
            f.write(f'language: "{self.language}"\n')
