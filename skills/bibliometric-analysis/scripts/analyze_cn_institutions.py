
import bibtexparser
import pandas as pd
import re
from collections import Counter
import matplotlib.pyplot as plt
import os

# Configure Matplotlib for Chinese support
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

def clean_institution(name):
    """
    Clean Chinese institution names by removing specific departments 
    to aggregate at University/Hospital level.
    """
    if not name:
        return ""
    
    # Remove obvious sub-departments to group by main entity
    # Pattern: remove training/department/office suffixes
    name = re.sub(r'(护理部|护理学院|医学院|附属.*医院|护理中心|管理研究所.*|教研室|科|部)$', '', name)
    
    # Handling common patterns like "University X School of Nursing"
    # For hospitals, we might want to keep the hospital name itself if it's a major entity
    
    # Remove leading/trailing symbols
    name = name.strip(';,. ')
    return name

def analyze_cn_institutions(bib_path, output_dir):
    print(f"开始分析中文机构: {bib_path}")
    
    if not os.path.exists(bib_path):
        print(f"错误: 找不到文件 {bib_path}")
        return

    with open(bib_path, 'r', encoding='utf-8') as f:
        db = bibtexparser.load(f)

    all_insts = []
    
    for entry in db.entries:
        # Check both affiliation and affiliations
        aff = entry.get('affiliation', '') or entry.get('affiliations', '')
        if not aff:
            continue
            
        # Split by semicolon
        parts = re.split(r'[;；]', aff)
        for p in parts:
            p = p.strip()
            if p:
                cleaned = clean_institution(p)
                if cleaned:
                    all_insts.append(cleaned)
    
    if not all_insts:
        print("警告: 未能从数据中提取到任何机构信息。")
        return

    inst_counts = Counter(all_insts)
    df = pd.DataFrame(inst_counts.most_common(20), columns=['institution', 'count'])
    
    print("\nTop 20 高产机构 (中文):")
    print(df.to_string(index=False))
    
    # Save to CSV
    os.makedirs(output_dir, exist_ok=True)
    csv_path = os.path.join(output_dir, 'top_institutions_cn.csv')
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"\n数据已保存到: {csv_path}")
    
    # Plotting
    plt.figure(figsize=(12, 8))
    colors = plt.cm.Blues(range(len(df)))[::-1]  # Gradient color
    
    plt.barh(range(len(df)), df['count'], color=colors, edgecolor='navy')
    plt.yticks(range(len(df)), df['institution'])
    plt.xlabel('发文数量', fontsize=12)
    plt.ylabel('机构名称', fontsize=12)
    plt.title('Top 20 高产研究机构 (中文文献)', fontsize=14, fontweight='bold')
    plt.grid(axis='x', alpha=0.3)
    
    # Add text labels on bars
    for i, count in enumerate(df['count']):
        plt.text(count + 0.1, i, str(count), va='center', fontweight='bold')
        
    plt.tight_layout()
    plot_path = os.path.join(output_dir, 'institution_ranking_cn.png')
    plt.savefig(plot_path, dpi=300)
    print(f"图表已保存: {plot_path}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--bib", default="projects/nursing_informatics_bibliometrics/data/split/refs_cn.bib")
    parser.add_argument("--output", default="projects/nursing_informatics_bibliometrics/results/cn")
    args = parser.parse_args()
    
    analyze_cn_institutions(args.bib, args.output)
