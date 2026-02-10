#!/usr/bin/env python3
"""
更新 thesaurus 文件，将不适合文献计量学分析的关键词标记为 null
"""

import json
import argparse
import os

# 定义不适合文献计量学的关键词列表
STOPWORDS_CATEGORIES = {
    '过于宽泛/通用': [
        '护理', '管理', '教育', '培训', '评估', '智能', '安全',
        '质量', '信息化', '信息化管理', '临床护理', '护理管理',
        '健康管理', '管理信息系统', '管理系统', '智能化管理',
        '数字化管理', '质量管理', '安全管理', '质控管理', '精细化管理'
    ],
    '研究方法/统计学术语': [
        '质性研究', '定性研究', '调查研究', '临床试验', 'Meta分析',
        '系统综述', '综述文献', '系统评价', '聚类分析', '内容分析法',
        '文献计量', '文献计量学', '文献综述', '述评', '预测模型',
        '信度', '效度', '评估工具', '评价指标', '评价体系',
        '模糊综合评价', '可用性评价', '舒适度评价', '质量考评',
        '研究进展', '证据总结', '态势分析'
    ],
    '通用描述/结果词': [
        '效果', '满意度', '舒适性', '准确性', '成功率', '成本',
        '效益', '成效', '安全性', '工作效率', '使用体验',
        '使用态度', '使用意愿', '意愿', '需求', '偏好', '体验',
        '患者体验', '患者满意度', '护理满意度', '课程满意度',
        '依从性', '锻炼依从性', '自我监测依从性'
    ],
    '通用人群/职业词': [
        '患者', '住院患者', '患者家属', '护士', '护生', '护理本科生',
        '研究生', '手术室护士', '重症护士', '专科护士', '社区护士',
        '妇产科护士', '临床护士', '麻醉手术护士', '新护士', '新入职护士',
        '老年人', '老年', '高龄老人', '老年女性', '儿童', '婴儿',
        '新生儿', '患儿', '早产儿', '孕妇', '产妇'
    ],
    '医学通用词（非护理工程特定）': [
        '并发症', '不良反应', '症状', '生命体征', '疼痛', '焦虑',
        '抑郁', '感染', '出血', '发热', '失眠', '功能障碍',
        '生活质量', '生存质量', '自我效能', '认知障碍', '失能',
        '失能评定', '日常生活能力', '自我护理能力', '疾病', '危重病', '危险因素'
    ],
    '动作/过程词': [
        '监测', '随访', '评估', '照护', '清洗', '测试', '诊断', '治疗'
    ],
    '期刊/发表相关': [
        '综述', '范围综述', '系统综述', '文献综述', '述评', '研究热点',
        '可视化分析', '专利分析', '文献计量', '文献计量学'
    ],
    '时间/阶段相关': [
        '术后', '术后康复', '围手术期', '围术期', '围手术期护理',
        '围术期护理', '化疗期', '术后感染', '术后腹胀'
    ]
}

def load_thesaurus(filepath):
    """加载 thesaurus JSON 文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_thesaurus(filepath, thesaurus):
    """保存 thesaurus JSON 文件"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(thesaurus, f, ensure_ascii=False, indent=2)

def update_stopwords(thesaurus, stopwords_categories, dry_run=False):
    """
    将不适合的关键词标记为 null

    Args:
        thesaurus: thesaurus 字典
        stopwords_categories: 停用词分类字典
        dry_run: 是否为试运行（不实际修改）

    Returns:
        统计信息字典
    """
    # 收集所有停用词
    all_stopwords = set()
    for category, keywords in stopwords_categories.items():
        all_stopwords.update(keywords)

    # 统计信息
    stats = {
        'total_keywords': len(thesaurus),
        'stopwords_found': 0,
        'already_null': 0,
        'updated_to_null': 0,
        'not_found': set(),
        'updates_by_category': {}
    }

    # 按类别统计
    for category, keywords in stopwords_categories.items():
        stats['updates_by_category'][category] = []

    # 更新 thesaurus
    for keyword in all_stopwords:
        if keyword in thesaurus:
            current_value = thesaurus[keyword]

            # 检查当前值是否已经是 null
            if current_value is None:
                stats['already_null'] += 1
            else:
                if not dry_run:
                    thesaurus[keyword] = None
                stats['updated_to_null'] += 1
                stats['stopwords_found'] += 1

                # 记录到对应类别
                for category, keywords in stopwords_categories.items():
                    if keyword in keywords:
                        stats['updates_by_category'][category].append({
                            'keyword': keyword,
                            'old_value': current_value
                        })
                        break
        else:
            stats['not_found'].add(keyword)

    stats['not_found'] = list(stats['not_found'])

    return stats

def print_stats(stats, dry_run=False):
    """打印统计信息"""
    print(f"\n{'='*60}")
    print(f"{'试运行模式' if dry_run else '更新完成'}")
    print(f"{'='*60}\n")

    print(f"总关键词数: {stats['total_keywords']}")
    print(f"停用词总数: {stats['stopwords_found'] + stats['already_null']}")
    print(f"  - 已是 null: {stats['already_null']}")
    print(f"  - 更新为 null: {stats['updated_to_null']}")

    if stats['not_found']:
        print(f"\n未找到的关键词 ({len(stats['not_found'])}个):")
        for kw in stats['not_found'][:20]:
            print(f"  - {kw}")
        if len(stats['not_found']) > 20:
            print(f"  ... 还有 {len(stats['not_found']) - 20} 个")

    print(f"\n按类别统计:")
    for category, updates in stats['updates_by_category'].items():
        if updates:
            print(f"\n  【{category}】({len(updates)}个):")
            for item in updates[:10]:
                print(f"    - {item['keyword']}: '{item['old_value']}' → null")
            if len(updates) > 10:
                print(f"    ... 还有 {len(updates) - 10} 个")

def generate_report(thesaurus, stats, output_path):
    """生成详细报告"""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# Thesaurus 更新报告\n\n")

        f.write("## 停用词统计\n\n")
        f.write(f"- 总关键词数: {stats['total_keywords']}\n")
        f.write(f"- 停用词总数: {stats['stopwords_found'] + stats['already_null']}\n")
        f.write(f"  - 已是 null: {stats['already_null']}\n")
        f.write(f"  - 更新为 null: {stats['updated_to_null']}\n\n")

        if stats['not_found']:
            f.write(f"## 未找到的关键词 ({len(stats['not_found'])}个)\n\n")
            for kw in stats['not_found']:
                f.write(f"- {kw}\n\n")

        f.write("## 按类别统计\n\n")
        for category, updates in stats['updates_by_category'].items():
            if updates:
                f.write(f"### {category} ({len(updates)}个)\n\n")
                for item in updates:
                    f.write(f"- {item['keyword']}: `{item['old_value']}` → null\n")
                f.write("\n")

        # 统计当前 null 值
        null_count = sum(1 for v in thesaurus.values() if v is None)
        f.write(f"## 更新后的 Thesaurus\n\n")
        f.write(f"- 总条目数: {len(thesaurus)}\n")
        f.write(f"- null 值条目: {null_count}\n")
        f.write(f"- 有效条目: {len(thesaurus) - null_count}\n\n")

def main():
    parser = argparse.ArgumentParser(
        description="更新 thesaurus 文件，将不适合文献计量学分析的关键词标记为 null"
    )
    parser.add_argument(
        '--input',
        required=True,
        help='输入 thesaurus JSON 文件路径'
    )
    parser.add_argument(
        '--output',
        help='输出文件路径（默认覆盖输入文件）'
    )
    parser.add_argument(
        '--report',
        help='生成详细报告的文件路径（如 stopwords_report.md）'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='试运行模式，不实际修改文件'
    )

    args = parser.parse_args()

    # 检查输入文件
    if not os.path.exists(args.input):
        print(f"错误: 输入文件不存在: {args.input}")
        return 1

    # 加载 thesaurus
    print(f"加载 thesaurus: {args.input}")
    thesaurus = load_thesaurus(args.input)

    # 备份原文件（如果不是试运行）
    if not args.dry_run:
        backup_path = args.input + '.backup'
        print(f"创建备份: {backup_path}")
        save_thesaurus(backup_path, thesaurus)

    # 更新停用词
    stats = update_stopwords(thesaurus, STOPWORDS_CATEGORIES, dry_run=args.dry_run)

    # 打印统计信息
    print_stats(stats, dry_run=args.dry_run)

    # 保存结果（如果不是试运行）
    if not args.dry_run:
        output_path = args.output or args.input
        save_thesaurus(output_path, thesaurus)
        print(f"\n已保存更新后的 thesaurus: {output_path}")

        # 生成备份报告
        if args.report:
            generate_report(thesaurus, stats, args.report)
            print(f"已生成报告: {args.report}")

    return 0

if __name__ == '__main__':
    exit(main())
