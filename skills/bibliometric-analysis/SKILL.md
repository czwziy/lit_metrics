---
name: bibliometric-analysis
description: 文献计量学多维度分析与可视化工具
---

# Bibliometric-Analysis

对 BibTeX 文献库进行多维度计量分析，包括发文趋势、作者合作、期刊分布、关键词演化、引文网络等，自动生成可视化图表和分析报告。

## 使用方法

```bash
python scripts/main.py \
  --config analysis_config.yaml \
  --bib references.bib \
  --output refs/plots \
  --type all
```

## 分析类型

| 类型 | 说明 |
|------|------|
| `all` | 全部分析（包含13种分析模块） |
| `trend` | 发文趋势 |
| `author` | 作者分析 |
| `journal` | 期刊分析 |
| `keyword` | 关键词分析 |
| `institution` | 机构/国家分析 |
| `citation` | 引文分析 |

**注**：`all` 类型还包含：突现检测、Price指数、共被引分析、时间切片分析、文献耦合分析、密度图可视化等高级分析。

## 参数

| 参数 | 必需 | 默认值 | 说明 |
|------|:----:|--------|------|
| `--config` | ✅ | - | 配置文件路径（YAML 格式） |
| `--bib` | ❌ | 配置文件指定 | 输入的 BibTeX 文件 |
| `--output` | ❌ | `refs/plots` | 输出目录（图表保存位置） |
| `--type` | ❌ | `all` | 分析类型 |
| `--thesaurus` | ❌ | - | 词表文件路径（关键词规范化） |

## 输出结果

### 图表文件

| 文件名 | 说明 |
|--------|------|
| `publication_trend.png` | 发文趋势图 |
| `top_authors.png` | 高产作者排名 |
| `author_collaboration.png` | 作者合作网络 |
| `top_journals.png` | 期刊分布 |
| `keyword_wordcloud.png` | 关键词词云 |
| `keyword_cooccurrence.png` | 关键词共现网络 |
| `burst_keywords.png` | 突现关键词 |
| `top_institutions.png` | 机构分布 |

### 数据文件

| 文件名 | 说明 |
|--------|------|
| `bibliometric_data.csv` | 完整文献数据（含解析后的作者、关键词列表） |
| `author_affiliations.csv` | 作者-单位关联表（含同名作者标记） |
| `analysis_report.txt` | 文本分析报告 |
| `author_disambiguation_report.txt` | 同名作者消歧报告（如检测到同名作者） |

