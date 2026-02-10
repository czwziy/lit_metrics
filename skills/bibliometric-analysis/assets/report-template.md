# 文献计量学分析报告

## 基本信息

- **分析日期**: {{date}}
- **数据来源**: {{source}}
- **文献数量**: {{total_papers}} 篇
- **时间范围**: {{year_range}}
- **分析类型**: {{analysis_type}}

---

## 一、数据概览

### 1.1 基本统计

| 指标 | 数值 |
|------|------|
| 总文献数 | {{total_papers}} |
| 年份范围 | {{year_range}} |
| 作者数量 | {{total_authors}} |
| 期刊数量 | {{total_journals}} |
| 关键词数量 | {{total_keywords}} |

### 1.2 文献类型分布

- 期刊文章: {{journal_articles}}
- 会议论文: {{conference_papers}}
- 书籍章节: {{book_chapters}}
- 其他: {{others}}

---

## 二、发文趋势分析

### 2.1 年度发文量

{{yearly_publications_table}}

### 2.2 增长趋势

- 年均增长率: {{annual_growth_rate}}%
- 累计发文量: {{cumulative_growth}}
- 趋势特征: {{trend_characteristics}}

### 2.3 发展阶段

| 阶段 | 时间范围 | 发文量 | 特征描述 |
|------|----------|--------|----------|
| 起步期 | {{stage1_period}} | {{stage1_count}} | {{stage1_description}} |
| 增长期 | {{stage2_period}} | {{stage2_count}} | {{stage2_description}} |
| 高峰期 | {{stage3_period}} | {{stage3_count}} | {{stage3_description}} |

---

## 三、作者分析

### 3.1 高产作者（Top {{top_n}}）

{{top_authors_table}}

### 3.2 作者合作网络

- 网络节点数: {{network_nodes}}
- 网络边数: {{network_edges}}
- 网络密度: {{network_density}}
- 平均聚类系数: {{avg_clustering_coefficient}}

### 3.3 核心作者群

根据普赖斯定律（N = 0.749 × sqrt(Mmax)），核心作者发文量应 ≥ {{core_author_threshold}} 篇。

- 核心作者数量: {{core_authors_count}}
- 核心作者发文占比: {{core_authors_percentage}}%

---

## 四、期刊分析

### 4.1 核心期刊（Top {{top_n}}）

{{top_journals_table}}

### 4.2 期刊分布特征

- 布拉德福分区：
  - 核心区期刊数: {{zone1_count}}
  - 相关区期刊数: {{zone2_count}}
  - 边缘区期刊数: {{zone3_count}}

### 4.3 学科分布

- 心理学: {{psychology_count}} 篇
- 护理学: {{nursing_count}} 篇
- 医学: {{medicine_count}} 篇
- 社会学: {{sociology_count}} 篇
- 其他: {{others_count}} 篇

---

## 五、关键词分析

### 5.1 高频关键词（Top {{top_n}}）

{{top_keywords_table}}

### 5.2 关键词共现网络

- 网络节点数: {{keyword_network_nodes}}
- 网络边数: {{keyword_network_edges}}
- 平均度数: {{avg_degree}}
- 模块数: {{modules}}

### 5.3 研究主题聚类

{{topic_clusters}}

### 5.4 突现关键词

{{burst_keywords_table}}

---

## 六、机构/国家分析

### 6.1 主要研究机构（Top {{top_n}}）

{{top_institutions_table}}

### 6.2 国家/地区分布（Top {{top_n}}）

{{top_countries_table}}

### 6.3 国际合作

- 国际合作文献数: {{international_collab_count}}
- 国际合作占比: {{international_collab_percentage}}%
- 主要合作网络: {{main_collaboration_networks}}

---

## 七、研究热点与发展趋势

### 7.1 当前研究热点

{{current_hotspots}}

### 7.2 新兴研究方向

{{emerging_directions}}

### 7.3 发展趋势预测

{{trend_prediction}}

---

## 八、建议与展望

### 8.1 对研究者的建议

{{researcher_recommendations}}

### 8.2 对研究机构的建议

{{institution_recommendations}}

### 8.3 对政策制定者的建议

{{policy_recommendations}}

---

## 九、局限性与未来工作

### 9.1 研究局限性

{{limitations}}

### 9.2 未来研究方向

{{future_directions}}

---

## 十、附录

### 10.1 图表索引

- 图1: 年度发文量分布
- 图2: 累计发文量趋势
- 图3: 年增长率趋势
- 图4: 高产作者排行
- 图5: 作者合作网络
- 图6: 核心期刊排行
- 图7: 期刊发文量分布
- 图8: 高频关键词排行
- 图9: 关键词词云
- 图10: 关键词共现网络
- 图11: 突现关键词时间线
- 图12: 主要研究机构排行
- 图13: 国家/地区分布

### 10.2 数据文件

- 原始数据: `{{original_data_file}}`
- 分析结果: `{{analysis_results_file}}`
- 图表文件: `{{plots_directory}}`

---

**报告生成时间**: {{generation_time}}
**分析工具**: 文献计量学分析系统 v1.0
