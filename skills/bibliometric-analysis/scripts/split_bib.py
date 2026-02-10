
import bibtexparser
from bibtexparser.bwriter import BibTexWriter
from bibtexparser.bibdatabase import BibDatabase
import re
import os

def contains_chinese(text):
    """Check if text contains Chinese characters"""
    if not text:
        return False
    return bool(re.search(r'[\u4e00-\u9fff]', str(text)))

def split_bib_by_source(input_file, output_cn, output_en):
    print(f"Reading {input_file}...")
    
    with open(input_file, 'r', encoding='utf-8') as bibtex_file:
        bib_database = bibtexparser.load(bibtex_file)

    cn_entries = []
    en_entries = []
    
    total = len(bib_database.entries)
    
    for entry in bib_database.entries:
        source = entry.get('source', '').upper()
        publisher = entry.get('publisher', '').upper()
        title = entry.get('title', '')
        journal = entry.get('journal', '').lower()
        
        # 强制归入英文/国际库的条件：
        # 1. 期刊名为 International Journal of Nursing Sciences
        # 2. 标题以 (英文) 或 （英文）结尾
        # 3. 标题本身不包含中文
        is_force_en = False
        if 'international journal of nursing sciences' in journal:
            is_force_en = True
        elif title.endswith('(英文)') or title.endswith('（英文）'):
            is_force_en = True
        elif not contains_chinese(title):
            is_force_en = True

        # 核心逻辑：只有来源是 CNKI 且 不是强制英文 且 标题含中文，才进中文库
        if ('CNKI' in source or 'CNKI' in publisher) and not is_force_en:
            cn_entries.append(entry)
        else:
            en_entries.append(entry)

    # Write outputs
    writer = BibTexWriter()
    
    # Save CN
    db_cn = BibDatabase()
    db_cn.entries = cn_entries
    os.makedirs(os.path.dirname(output_cn), exist_ok=True)
    with open(output_cn, 'w', encoding='utf-8') as f:
        f.write(writer.write(db_cn))
        
    # Save EN
    db_en = BibDatabase()
    db_en.entries = en_entries
    os.makedirs(os.path.dirname(output_en), exist_ok=True)
    with open(output_en, 'w', encoding='utf-8') as f:
        f.write(writer.write(db_en))

    print("-" * 30)
    print(f"Total Entries: {total}")
    print(f"Split Result:")
    print(f"  [CN] Chinese Research (CNKI + CN Title): {len(cn_entries)}")
    print(f"  [EN] International Research (Other/EN Title): {len(en_entries)}")
    print("-" * 30)
    print(f"Saved to:\n  CN: {output_cn}\n  EN: {output_en}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Split BibTeX file by source and language")
    parser.add_argument("--input", required=True, help="Input BibTeX file path")
    parser.add_argument("--out-cn", required=True, help="Output path for CNKI references")
    parser.add_argument("--out-en", required=True, help="Output path for other references")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"Error: Input file not found: {args.input}")
        exit(1)
        
    split_bib_by_source(args.input, args.out_cn, args.out_en)
