---
name: screen-bib
description: 新一代纯LLM文献筛选工具
---

# Screen-Bib

使用可配置的 LLM 对 BibTeX 文献进行双参数（主题+目的）评估。

## 特性
- **纯 LLM 评分**: 摒弃关键词规则，完全依赖语义理解。
- **双参数评估**: 同时考量 "Topic" 和 "Objective"。
- **灵活模式**: 支持 "Single" (轮询) 和 "Multi" (全量) 模式。
- **断点续传**: 自动记录进度到 `.jsonl` 文件，支持随时中断和恢复。
- **中间结果保护**: 支持各批次实时写入，防止数据丢失。

## 使用方法

### 1. 初始化配置
指定目标 BibTeX 文件路径，工具会自动在同级或上级目录创建 `screen` 文件夹并生成配置文件：
```bash
python scripts/main.py init d:/path/to/your/references.bib
```

### 2. 修改配置
编辑生成的 `.yaml` 配置文件（例如 `screen/screening_config_references.yaml`）：
- **必须修改**: `topic` (研究主题) 和 `objective` (研究目的)。
- **可选修改**: `context_keywords` (上下文), `mode` (模式), `providers` (使用的模型), `batch_size` (批次大小), `custom_task` (自定义任务)。

### 3. 运行筛选
使用生成的配置文件运行：
```bash
python scripts/main.py run --config d:/path/to/screen/screening_config_references.yaml
```

### 4. 生成 Excel 报告

**方式一：自动合并（推荐）**
基于配置文件自动查找进度文件并生成报告：
```bash
python scripts/main.py auto-merge --config d:/path/to/screen/screening_config_references.yaml
```

**方式二：手动合并**
手动指定进度文件生成报告（适用于部分合并或特殊场景）：
```bash
python scripts/main.py merge \
  --bib d:/path/to/your/references.bib \
  --output d:/path/to/screen/results.xlsx \
  --mode single \
  d:/path/to/screen/progress_file1.jsonl \
  d:/path/to/screen/progress_file2.jsonl
```

**参数说明**：
- `auto-merge --config`: 配置文件路径（自动查找所有进度文件）
- `merge --bib`: 原始 BibTeX 文件路径（必需）
- `merge --output`: 输出 Excel 文件路径（必需）
- `merge --mode`: 合并模式，`single`（单列）或 `multi`（多列），默认为 `multi`
- `merge jsonl_files`: 一个或多个进度文件路径（必需）

**模式区别**：
- **single 模式**: 合并为单列结果（`Final_Score`, `Final_Reason`, `Evaluator`），适用于轮询模式
- **multi 模式**: 每个 provider 独立列（`Provider1_Score`, `Provider1_Reason` 等），适用于全量模式

### 5. 导出选中的文献

基于人工审核结果（`Human_Decision` 列）导出选中的文献到新的 BibTeX 文件：

```bash
python main.py export \
  --excel screen/save_dedup_results.xlsx \
  --bib processed/save_dedup.bib \
  --output data/selected.bib
```

**参数说明**：
- `--excel`: Excel 报告文件路径（必需）
- `--bib`: 原始 BibTeX 文件路径（必需）
- `--output`: 输出 BibTeX 文件路径（必需）

**筛选规则**：
导出 `Human_Decision` 列为以下值的文献：
- 数字 `1`（或任何非零数字）
- 字符串 `"1"`, `"yes"`, `"include"`, `"included"` 等
- 不导出：空值、`0`、`"no"`、`"exclude"` 等

## 输出格式

生成的 Excel 文件包含以下列：

### 通用列
- **ID**: 文献唯一标识符
- **Title**: 文献标题
- **Abstract**: 文献摘要
- **Human_Decision**: 人工决策列（空白，供人工审核时填写）

### Single 模式附加列
- **Final_Score**: 最终得分
- **Final_Reason**: 评分理由
- **Custom_Result**: 自定义结果
- **Evaluator**: 评估者（provider 信息）
- **Model_Used**: 使用的模型
- **Avg_Score**, **Max_Score**, **Divergence**: 统计信息

### Multi 模式附加列
- **{Provider}_Score**: 每个 provider 的得分
- **{Provider}_Reason**: 每个 provider 的理由
- **{Provider}_Custom**: 每个 provider 的自定义结果
- **Avg_Score**: 平均得分
- **Max_Score**: 最高得分
- **Divergence**: 得分标准差（评估一致性）

## 配置参数详解

### 必需参数
- **topic**: 研究主题（LLM 判断相关性的核心依据）
- **objective**: 研究目的（辅助 LLM 理解筛选目标）
- **criterion**: 筛选标准列表（详细说明哪些文献应该被纳入）

### 执行模式
- **mode**: `single`（轮询，高吞吐）或 `multi`（全量，所有模型都评分）

### 性能调优
- **max_workers**: 并发线程数（建议 3-10）
- **batch_size**: 进度保存频率（每 N 篇写入一次）
- **inference_batch_size**: 单次 LLM 请求评估的文献数（建议 5-10）
- **max_tokens**: LLM 最大生成 Token 数（建议 4096-8192）

### 其他参数
- **custom_prompt**: 自定义提示词（附加到默认提示词后）
- **enable_cache**: 是否启用本地缓存（节省费用）
- **language**: 输出语言（`Chinese` 或 `English`）

## 最佳实践

1. **初次筛选**: 使用 `single` 模式 + 多个 providers 进行轮询，提高吞吐量
2. **重要项目**: 使用 `multi` 模式获取多个模型的独立评分，提高可靠性
3. **断点续传**: 随时可以中断（Ctrl+C），再次运行相同命令会自动跳过已处理的文献
4. **人工审核**: 在 `Human_Decision` 列添加人工判断，用于训练数据或质量评估
5. **定期备份**: 进度文件（`.jsonl`）是筛选的核心数据，建议定期备份

