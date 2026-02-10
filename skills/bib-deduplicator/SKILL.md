---
name: bib-deduplicator
description: 合并、清洗和去重多个数据库的文献导出文件
version: 1.0.0
tags: [bibtex, deduplication, cleanup]
---

# Bib Deduplicator

合并、清洗和去重多个数据库的文献导出文件（支持 .bib, .nbib, .txt）。

## 基本用法

```bash
# 分析模式（生成配置文件）
python .agent/skills/bib-deduplicator/scripts/dedup_bib.py \
  --analyze-only \
  --output data/deduped/refs.bib

# 使用配置文件清理+去重
python .agent/skills/bib-deduplicator/scripts/dedup_bib.py \
  --cleanup-config data/deduped/cleanup_config.yaml \
  --output data/deduped/refs_cleaned.bib

# 手动指定文件
python .agent/skills/bib-deduplicator/scripts/dedup_bib.py \
  --wos path/to/wos.bib \
  --scopus path/to/scopus.bib \
  --pubmed path/to/pubmed.nbib \
  --cnki path/to/cnki.txt \
  --output path/to/deduped.bib

# 剔除指定期刊的文献（命令行方式）
python .agent/skills/bib-deduplicator/scripts/dedup_bib.py \
  --wos path/to/wos.bib \
  --exclude-journals "Nature" "Science" "Cell" \
  --output path/to/deduped.bib

# 使用配置文件剔除期刊（推荐方式）
python .agent/skills/bib-deduplicator/scripts/dedup_bib.py \
  --cleanup-config data/deduped/cleanup_config.yaml \
  --output path/to/deduped.bib
```

配置文件中的期刊过滤示例：
```yaml
journal:
  enabled: true
  excluded: ["Nature", "Science", "Cell", "PNAS"]
  case_sensitive: false
```

## 命令行参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--wos` | `None` | WoS导出文件路径 |
| `--scopus` | `None` | Scopus导出文件路径 |
| `--pubmed` | `None` | PubMed导出文件路径 (.nbib) |
| `--cnki` | `None` | CNKI导出文件路径 (.txt) |
| `--output` | *必需* | 输出文件路径 |
| `--analyze-only` | `False` | 仅分析数据，生成配置文件 |
| `--cleanup-config` | `None` | 清理配置文件路径 |
| `--no-cleanup` | `False` | 禁用清理，直接去重 |
| `--exclude-journals` | `None` | 指定要剔除的期刊名称（支持部分匹配，可指定多个） |
| `--journal-case-sensitive` | `False` | 期刊名称匹配时区分大小写 |

## 默认行为

- **去重优先级**：WoS > Scopus > PubMed > CNKI
- **去重层级**：
  1. DOI匹配
  2. 标题+年份匹配
  3. 作者+标题模糊匹配
- **字段合并**：摘要优先使用 PubMed，关键词合并去重

## 配置文件

`cleanup_config.yaml` 示例：

```yaml
# 年份过滤
year:
  enabled: true
  min: 2015
  max: 2026

# 文献类型过滤
type:
  enabled: true
  allowed: [article, review, conference, book]

# 摘要过滤
abstract:
  enabled: true
  require: false  # false=仅统计，true=过滤无摘要文献
  merge_priority: [PubMed, Scopus, WoS]

# 期刊过滤
journal:
  enabled: false
  excluded: []  # 要剔除的期刊名称列表，如: ["Nature", "Science"]
  case_sensitive: false  # 是否区分大小写
  top_journals: []  # 自动生成：数据中出现最多的期刊列表

# 字段优先级
field_priority:
  default: [WoS, Scopus, PubMed, CNKI]
  abstract: [PubMed, Scopus, WoS]
```

## 输出

- **去重报告**：`dedup_report_TIMESTAMP.md`
- **清理配置**：`cleanup_config.yaml`（分析模式）
- **清洗后文件**：标准BibTeX格式

## 测试

```bash
cd tests/bib-deduplicator
python -m pytest test_deduplicator.py -v
```
