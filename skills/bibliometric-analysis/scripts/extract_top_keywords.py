#!/usr/bin/env python3
"""
从 thesaurus文件中提取前N个关键词（按词频排名）
"""

import json
import argparse
import os
import re
from collections import OrderedDict, Counter
import bibtexparser


def extract_keywords_with_freq(bib_path):
    """
    从BibTeX文件中提取关键词及其频率

    Args:
        bib_path: BibTeX文件路径

    Returns:
        Counter对象，包含关键词及其出现频率
    """
    print(f"正在读取 {bib_path}...")
    with open(bib_path, 'r', encoding='utf-8') as f:
        db = bibtexparser.load(f)

    all_keywords = []
    for entry in db.entries:
        # 检查标准字段
        kws_list = []
        if 'keywords' in entry and entry['keywords']:
            kws_list.append(entry['keywords'])
        if 'author_keywords' in entry and entry['author_keywords']:
            kws_list.append(entry['author_keywords'])

        combined = ";".join(kws_list)

        # 按中英文分号逗号分割
        parts = re.split(r'[;；,，]', combined)

        for kw in parts:
            kw = kw.strip()
            # 清理换行符
            kw = kw.replace('\n', ' ')
            if kw:
                all_keywords.append(kw)

    counter = Counter(all_keywords)
    print(f"找到 {len(counter)} 个唯一关键词")
    return counter


def extract_top_keywords(thesaurus_path, output_path, top_n=1000, sort_by='frequency', bib_path=None):
    """
    提取前N个关键词并保存

    Args:
        thesaurus_path: 输入thesaurus文件路径
        output_path: 输出文件路径
        top_n: 提取的关键词数量
        sort_by: 排序方式
            - 'frequency': 按BibTeX中的词频排序（需要bib_path）
            - 'original': 按原始顺序（JSON文件中的顺序）
            - 'alphabetical': 按字母顺序
        bib_path: BibTeX文件路径（当sort_by='frequency'时必需）
    """
    # 读取 thesaurus
    with open(thesaurus_path, 'r', encoding='utf-8') as f:
        thesaurus = json.load(f)

    # 根据排序方式提取前N个关键词
    if sort_by == 'frequency':
        if not bib_path:
            raise ValueError("sort_by='frequency' requires bib_path parameter")

        # 从BibTeX提取词频
        keyword_freq = extract_keywords_with_freq(bib_path)

        # 按频率排序，取前N个
        top_keywords = [kw for kw, _ in keyword_freq.most_common(top_n)]

        # 从thesaurus中提取这些关键词
        items = []
        not_found = []
        for kw in top_keywords:
            if kw in thesaurus:
                items.append((kw, thesaurus[kw]))
            else:
                not_found.append(kw)

        if not_found:
            print(f"警告：以下{len(not_found)}个高频关键词在thesaurus中未找到：")
            for kw in not_found[:10]:
                print(f"  - {kw}")
            if len(not_found) > 10:
                print(f"  ... 还有 {len(not_found) - 10} 个")

    elif sort_by == 'original':
        # 按原始顺序（保持JSON中的顺序）
        items = list(thesaurus.items())[:top_n]
    elif sort_by == 'alphabetical':
        # 按字母顺序
        sorted_items = sorted(thesaurus.items(), key=lambda x: x[0].lower())
        items = sorted_items[:top_n]
    else:
        raise ValueError(f"Unknown sort_by: {sort_by}")

    # 创建新的 thesaurus
    top_thesaurus = OrderedDict(items)

    # 保存
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(top_thesaurus, f, ensure_ascii=False, indent=2)

    # 统计信息
    null_count = sum(1 for v in top_thesaurus.values() if v is None)
    valid_count = len(top_thesaurus) - null_count

    print(f"提取前{top_n}个关键词完成")
    print(f"  - 总数: {len(top_thesaurus)}")
    print(f"  - 有效值: {valid_count}")
    print(f"  - null值: {null_count}")
    print(f"  - 排序方式: {sort_by}")
    print(f"\n已保存到: {output_path}")

    # 列出一些示例
    print("\n示例关键词 (前20个):")
    for i, (key, value) in enumerate(list(top_thesaurus.items())[:20]):
        if value is None:
            print(f"  {i+1:2d}. {key}: null")
        else:
            print(f"  {i+1:2d}. {key}: {value}")

    return top_thesaurus


def main():
    parser = argparse.ArgumentParser(
        description="从thesaurus文件中提取前N个关键词（按词频排名）"
    )
    parser.add_argument(
        '--input',
        default='projects/nursing_engineering_bibliometric/data/thesaurus_cnki.json',
        help='输入thesaurus文件路径'
    )
    parser.add_argument(
        '--output',
        default='projects/nursing_engineering_bibliometric/data/thesaurus_cnki_top1000.json',
        help='输出文件路径'
    )
    parser.add_argument(
        '--bib',
        default='projects/nursing_engineering_bibliometric/data/selected_cnki.bib',
        help='BibTeX文件路径（当sort_by=frequency时必需）'
    )
    parser.add_argument(
        '--top_n',
        type=int,
        default=1000,
        help='提取的关键词数量'
    )
    parser.add_argument(
        '--sort_by',
        default='frequency',
        choices=['frequency', 'original', 'alphabetical'],
        help='排序方式：frequency=按词频排序（文献计量学标准），original=按JSON顺序，alphabetical=按字母顺序'
    )

    args = parser.parse_args()

    # 检查输入文件
    if not os.path.exists(args.input):
        print(f"错误: 输入文件不存在: {args.input}")
        return 1

    # 检查BibTeX文件（当sort_by=frequency时）
    if args.sort_by == 'frequency':
        if not os.path.exists(args.bib):
            print(f"错误: BibTeX文件不存在: {args.bib}")
            return 1

    # 提取关键词
    extract_top_keywords(args.input, args.output, args.top_n, args.sort_by, args.bib)

    return 0


if __name__ == '__main__':
    exit(main())
