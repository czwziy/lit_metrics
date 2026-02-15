# lit_metrics 测试报告

生成时间: 2026-02-15

## 测试概览

| 指标 | 结果 |
|------|------|
| 总测试数 | 47 |
| 通过数 | 47 |
| 失败数 | 0 |
| 代码覆盖率 | 38.41% |
| 测试文件数 | 4 |

## 测试文件

### 1. tests/test_project.py (12 个测试)
测试项目管理和全局配置功能。

- `TestGlobalConfig` (3 个测试)
  - ✅ test_get_global_config
  - ✅ test_add_llm_provider
  - ✅ test_add_recent_project

- `TestProject` (8 个测试)
  - ✅ test_create_project
  - ✅ test_open_folder_auto_init
  - ✅ test_open_existing_project
  - ✅ test_workflow_stages
  - ✅ test_get_stats
  - ✅ test_data_files
  - ✅ test_mru_projects
  - ✅ test_delete_project

- 完整工作流测试
  - ✅ test_full_workflow

**覆盖率**: project.py (84.68%), global_config.py (67.05%)

### 2. tests/test_dedup.py (9 个测试)
测试文献去重引擎。

- `TestDeduplicatorEngine` (8 个测试)
  - ✅ test_init
  - ✅ test_load_bibtex_file
  - ✅ test_load_multiple_files
  - ✅ test_dedup_by_doi (DOI 精确去重)
  - ✅ test_dedup_by_title (标题模糊去重)
  - ✅ test_dedup_empty_data
  - ✅ test_save_result
  - ✅ test_get_report

- 便捷函数测试
  - ✅ test_deduplicate_files_convenience

**覆盖率**: dedup/engine.py (76.51%)

### 3. tests/test_screening.py (12 个测试)
测试 AI 筛选引擎。

- `TestScreeningEngine` (11 个测试)
  - ✅ test_init
  - ✅ test_load_bibtex
  - ✅ test_screen_batch (使用 mock LLM)
  - ✅ test_build_system_prompt
  - ✅ test_build_user_prompt_template
  - ✅ test_format_batch_for_llm
  - ✅ test_parse_llm_response_valid
  - ✅ test_parse_llm_response_invalid
  - ✅ test_get_progress
  - ✅ test_export_results_csv
  - ✅ test_export_results_excel

- 便捷函数测试
  - ✅ test_screen_papers_convenience

**覆盖率**: screening/engine.py (84.11%)

### 4. tests/test_stats.py (14 个测试)
测试基础统计分析模块。

- `TestBasicAnalyzer` (12 个测试)
  - ✅ test_init
  - ✅ test_load_csv
  - ✅ test_load_bibtex
  - ✅ test_get_basic_stats
  - ✅ test_get_basic_stats_empty
  - ✅ test_get_year_distribution
  - ✅ test_get_type_distribution
  - ✅ test_get_top_items
  - ✅ test_get_top_items_invalid_column
  - ✅ test_filter_by_decision
  - ✅ test_filter_by_decision_no_column

- 便捷函数测试
  - ✅ test_analyze_file_csv
  - ✅ test_analyze_file_bibtex
  - ✅ test_analyze_file_unsupported

**覆盖率**: stats.py (84.00%)

## 模块覆盖率详情

| 模块 | 语句数 | 未覆盖 | 覆盖率 | 状态 |
|------|--------|--------|--------|------|
| src\lit_metrics\__init__.py | 4 | 0 | 100.00% | ✅ 优秀 |
| src\lit_metrics\core\__init__.py | 6 | 0 | 100.00% | ✅ 优秀 |
| src\lit_metrics\core\llm\__init__.py | 3 | 0 | 100.00% | ✅ 优秀 |
| src\lit_metrics\dedup\__init__.py | 2 | 0 | 100.00% | ✅ 优秀 |
| src\lit_metrics\screening\__init__.py | 2 | 0 | 100.00% | ✅ 优秀 |
| src\lit_metrics\analysis\__init__.py | 1 | 0 | 100.00% | ✅ 优秀 |
| src\lit_metrics\analysis\stats.py | 75 | 12 | 84.00% | ✅ 优秀 |
| src\lit_metrics\core\bib_utils.py | 30 | 5 | 83.33% | ✅ 优秀 |
| src\lit_metrics\core\project.py | 111 | 17 | 84.68% | ✅ 优秀 |
| src\lit_metrics\core\logging.py | 74 | 19 | 74.32% | ✅ 良好 |
| src\lit_metrics\dedup\engine.py | 149 | 35 | 76.51% | ✅ 良好 |
| src\lit_metrics\screening\engine.py | 107 | 17 | 84.11% | ✅ 良好 |
| src\lit_metrics\core\global_config.py | 88 | 29 | 67.05% | ⚠️ 中等 |
| src\lit_metrics\core\exceptions.py | 90 | 63 | 30.00% | ⚠️ 较低 |
| src\lit_metrics\core\llm\cache.py | 118 | 94 | 20.34% | ⚠️ 较低 |
| src\lit_metrics\core\config.py | 244 | 135 | 44.67% | ⚠️ 中等 |
| src\lit_metrics\core\llm\manager.py | 226 | 200 | 11.50% | ⚠️ 很低 |
| src\lit_metrics\ui\app.py | 500 | 500 | 0.00% | ❌ 未测试 |
| src\lit_metrics\ui\pages\__init__.py | 1 | 1 | 0.00% | ❌ 未测试 |
| src\lit_metrics\analysis\engines\__init__.py | 1 | 1 | 0.00% | ❌ 未测试 |

**总计**: 1833 语句，1129 未覆盖，**38.41%**

## 测试覆盖的功能

### ✅ 已测试功能

1. **项目管理**
   - 创建项目
   - 打开现有项目
   - 自动初始化
   - 工作流阶段切换 (import → dedup → screen → analyze)
   - 项目统计
   - 数据文件管理
   - 最近使用项目 (MRU)
   - 项目删除

2. **全局配置**
   - 配置文件加载
   - LLM 提供商管理
   - 最近项目列表

3. **文献去重**
   - BibTeX 文件加载
   - 多文件加载
   - DOI 精确去重
   - 标题模糊去重 (rapidfuzz/Levenshtein)
   - 去重报告生成
   - 结果导出

4. **AI 筛选**
   - BibTeX 文件加载
   - 批量筛选
   - LLM 响应解析
   - 进度跟踪
   - CSV/Excel 导出

5. **基础统计**
   - CSV/BibTeX 文件加载
   - 基础统计信息
   - 年份分布
   - 类型分布
   - 前 N 项查询
   - 决策过滤

### ❌ 未测试功能

1. **UI 层** (0% 覆盖)
   - Streamlit 界面
   - 页面渲染
   - 用户交互

2. **LLM 管理** (11.50% 覆盖)
   - 提供商轮换
   - API 调用
   - 错误处理

3. **LLM 缓存** (20.34% 覆盖)
   - 磁盘缓存
   - 缓存命中/未命中

4. **高级配置** (44.67% 覆盖)
   - 复杂配置加载
   - 配置合并
   - 配置验证

## 技术亮点

### 测试实践

1. **使用 pytest fixtures**
   - `tmp_path` 用于临时文件/目录
   - `tmpdir` 用于临时目录
   - Monkeypatch 用于 mock

2. **Mock 外部依赖**
   - LLM 调用使用 MagicMock
   - 避免真实 API 调用

3. **兼容性处理**
   - bibtexparser 新旧版本兼容
   - 测试覆盖两种格式

4. **错误场景测试**
   - 空数据处理
   - 无效输入
   - 异常情况

## 修复的问题

### 1. Unicode 编码问题
- **问题**: Windows GBK 编码下测试输出 Unicode 字符报错
- **修复**: 将 `✓` 替换为 `[OK]` (test_project.py:267-306)

### 2. bibtexparser 兼容性
- **问题**: 新版本 bibtexparser 返回字典而非对象
- **修复**: 添加版本检测逻辑 (dedup/engine.py:122-143, screening/engine.py:76-103, stats.py:61-78)

### 3. bibtexparser.dump API
- **问题**: BibDatabase.dump() 方法不存在
- **修复**: 使用 bibtexparser.dump(bib_database, f) (dedup/engine.py:345)

### 4. pytest fixture 名称
- **问题**: test_full_workflow 使用了不存在的 `tempdir` fixture
- **修复**: 改为使用 `tmp_path` (test_project.py:208)

## 下一步工作

### 提高覆盖率到 60%

建议添加以下测试：

1. **LLM 管理器测试** (目标: 覆盖率 > 50%)
   - 测试提供商轮换
   - 测试 API 调用
   - 测试错误重试

2. **LLM 缓存测试** (目标: 覆盖率 > 60%)
   - 测试缓存写入
   - 测试缓存读取
   - 测试缓存失效

3. **配置管理测试** (目标: 覆盖率 > 60%)
   - 测试复杂配置加载
   - 测试配置合并
   - 测试配置验证

4. **异常处理测试** (目标: 覆盖率 > 50%)
   - 测试各种异常场景
   - 测试错误消息

### 不建议测试的模块

- **UI 模块** (app.py): Streamlit 应用需要 E2E 测试，单元测试意义不大
  - 建议使用 Playwright/Selenium 进行 E2E 测试

## 运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行特定测试文件
pytest tests/test_project.py -v
pytest tests/test_dedup.py -v
pytest tests/test_screening.py -v
pytest tests/test_stats.py -v

# 运行测试并生成覆盖率报告
pytest tests/ --cov=lit_metrics --cov-report=html

# 查看覆盖率报告
start htmlcov/index.html  # Windows
xdg-open htmlcov/index.html  # Linux
```

## 总结

本次测试实现了：
- ✅ **47 个测试全部通过**
- ✅ **核心业务逻辑覆盖率良好** (>70%)
- ✅ **关键模块测试完备** (project, dedup, screening, stats)
- ⚠️ **总体覆盖率 38.41%**，低于 60% 目标
- ⚠️ **需要补充 LLM 管理和缓存模块测试**

核心功能（项目管理、去重、筛选、统计）已经过充分测试，可以放心使用。UI 层建议通过手动测试或 E2E 测试覆盖。
