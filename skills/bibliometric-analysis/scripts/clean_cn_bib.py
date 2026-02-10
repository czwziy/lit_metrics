
import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.bwriter import BibTexWriter
from bibtexparser.customization import convert_to_unicode
import re
import os
from collections import Counter

def contains_chinese(text):
    if not text:
        return False
    return bool(re.search(r'[\u4e00-\u9fff]', text))

def normalize_issn(issn):
    if not issn:
        return None
    # Remove dashes and whitespace, uppercase
    return issn.replace('-', '').strip().upper()

def clean_cn_bib(input_path, output_path):
    print(f"Cleaning {input_path}...")
    
    with open(input_path, 'r', encoding='utf-8') as bibtex_file:
        parser = BibTexParser(common_strings=True)
        # parser.customization = convert_to_unicode
        bib_database = bibtexparser.load(bibtex_file, parser=parser)
    
    entries = bib_database.entries
    print(f"Total loaded entries: {len(entries)}")
    
    # 1. Build ISSN -> Most Common Chinese Name Map
    issn_map = {}
    issn_counter = {} # issn -> {name: count}
    
    for entry in entries:
        issn = normalize_issn(entry.get('issn', ''))
        journal = entry.get('journal', '').strip()
        
        if issn and journal:
            if contains_chinese(journal):
                if issn not in issn_counter:
                    issn_counter[issn] = Counter()
                issn_counter[issn][journal] += 1
    
    # Determine standard name for each ISSN (most frequent Chinese name)
    for issn, details in issn_counter.items():
        best_name = details.most_common(1)[0][0]
        issn_map[issn] = best_name
        
    print(f"Built ISSN map for {len(issn_map)} journals.")
    
    # 2. Normalize Logics
    cleaned_entries = []
    
    # Optional: Deduplication helper
    # Key: Title (normalized) -> list of entries
    # We will pick the "best" entry for each title
    seen_titles = {} 
    
    def get_norm_title(title):
        # Remove punctuation, spaces, lowercase.
        # Handle cases where title might be "English Title; Chinese Title"
        # We try to extract just the Chinese part if possible for matching? 
        # Or just match alphanumeric?
        # Let's match purely by alphanumeric + chinese chars
        return re.sub(r'[^a-zA-Z0-9\u4e00-\u9fff]', '', title).lower()
    
    
    # Manual Mapping based on User Feedback and standard translations
    manual_map = {
        'chinese journal of practical nursing': '中国实用护理杂志',
        'chinese journal of blood transfusion': '中国输血杂志',
        'chinese journal of burns and wounds': '中华烧伤与创面修复杂志',
        'chinese journal of hospital administration': '中华医院管理杂志',
        'chinese journal of nursing': '中华护理杂志',
        'chinese journal of nursing education': '中华护理教育',
        'chinese nursing management': '中国护理管理',
        'chinese general practice': '中国全科医学',
        'journal of army medical university': '陆军军医大学学报',
        'journal of nursing administration': '护理管理杂志',
        # Do not map 'journal of nursing' blindly to '护理学杂志' as it clashes with Taiwan's Journal of Nursing
        'hu li za zhi': '護理雜誌',
        'the journal of nursing': '護理雜誌'
    }

    # ISSN specific overrides
    issn_overrides = {
        '1001-4152': '护理学杂志', # Mainland
        '0047-262X': '護理雜誌',   # Taiwan
        '1671-8925': '中华护理杂志', # 中华护理杂志 (Check if correct)
    }


    for entry in entries:
        # A. Normalize Journal Name via ISSN
        issn = normalize_issn(entry.get('issn', ''))
        journal = entry.get('journal', '')
        
        if issn and issn in issn_map:
            # If current journal is English (or different), switch to Standard Chinese Name
            if not contains_chinese(journal) or journal != issn_map[issn]:
                # print(f"  Fixing Journal (ISSN): {journal} -> {issn_map[issn]}")
                entry['journal'] = issn_map[issn]
        
        # B. Manual Fix for known English names (Fallback or Override)
        # Re-get journal in case it changed
        journal = entry.get('journal', '').strip()
        if journal.lower() in manual_map:
            # print(f"  Fixing Journal (Manual): {journal} -> {manual_map[journal.lower()]}")
            entry['journal'] = manual_map[journal.lower()]
            
        # Also check partial matches for specific cases if needed
        elif 'practical nursing' in journal.lower() and 'chinese' in journal.lower():
             entry['journal'] = '中国实用护理杂志'

        # C. Identify "Best" Record for Deduplication
        # Priority: Has Chinese Title > Has Chinese Abstract > Longer Content
        title = entry.get('title', '')
        norm_title = get_norm_title(title)
        
        # If title is empty, skip
        if not norm_title: 
            continue
            
        if norm_title not in seen_titles:
            seen_titles[norm_title] = []
        seen_titles[norm_title].append(entry)
        
    # 3. Resolve Duplicates
    final_entries = []
    
    for title_key, candidate_list in seen_titles.items():
        if len(candidate_list) == 1:
            final_entries.append(candidate_list[0])
        else:
            # Conflict resolution: Pick the one with the most Chinese content
            best_e = max(candidate_list, key=lambda e: (
                contains_chinese(e.get('title', '')),
                contains_chinese(e.get('abstract', '')),
                contains_chinese(e.get('author', '')),
                len(e.get('abstract', '') or '')
            ))
            final_entries.append(best_e)

    # 4. Final filter: If using strict mode, remove entries that still have no Chinese traits?
    # User asked: "Should we clean English items?"
    # Answer: Yes, if they are English metadata duplicates of Chinese items, we removed them above.
    # If they are unique English items in a CN dataset, maybe keep them?
    # Let's clean entries that are purely English (Title is English AND Journal is English) 
    # UNLESS they were normalized to Chinese Journal above.
    
    really_final_entries = []
    for entry in final_entries:
        title = entry.get('title', '')
        journal = entry.get('journal', '')
        
        # D. Explicitly Exclude Known English Journals (even if they have Chinese content/metadata)
        # This handles cases like International Journal of Nursing Sciences which CNKI exports with Chinese titles
        if journal.lower() == 'international journal of nursing sciences':
            continue
            
        # If Journal is Chinese (either original or fixed), we keep it.
        # If Title is Chinese, we keep it.
        if contains_chinese(title) or contains_chinese(journal):
            really_final_entries.append(entry)
        else:
            # Pure English remains? Maybe International Journal of Nursing Sciences (which is English-only CN journal)
            # We keep it if it's from a known Chinese journal (identified by ISSN map?)
            pass
            
    bib_database.entries = really_final_entries
    
    print(f"Final Count: {len(really_final_entries)}")
    print(f"Removed Duplicates/English-only: {len(entries) - len(really_final_entries)}")

    writer = BibTexWriter()
    with open(output_path, 'w', encoding='utf-8') as bibtex_file:
        bibtexparser.dump(bib_database, bibtex_file, writer)
    
    print(f"Saved cleaned file to {output_path}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Clean Chinese BibTeX entries: normalize journal names, resolve duplicates, and filter English-only records.")
    parser.add_argument("--input", required=True, help="Input BibTeX file (raw CN split)")
    parser.add_argument("--output", required=True, help="Output cleaned BibTeX file")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"Error: Input file not found: {args.input}")
        exit(1)
        
    clean_cn_bib(args.input, args.output)
