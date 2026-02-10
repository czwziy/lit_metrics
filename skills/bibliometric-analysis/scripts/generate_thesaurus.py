
import os
import sys
import json
import argparse
import time
import re
from collections import Counter
import bibtexparser

# Add tools directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
# Skill path: .agent/skills/bibliometric-analysis/scripts/
# Tools path: .agent/skills/tools/
# Relative: ../../tools
tools_dir = os.path.abspath(os.path.join(current_dir, "../../tools"))
if tools_dir not in sys.path:
    sys.path.append(tools_dir)

try:
    from llm_manager import LLMManager
except ImportError:
    print(f"Error: Could not import LLMManager. Searched in {tools_dir}")
    print("Please ensure .agent/skills/tools/llm_manager.py exists.")
    sys.exit(1)

try:
    from json_repair import repair_and_parse_json
    JSON_REPAIR_AVAILABLE = True
except ImportError:
    JSON_REPAIR_AVAILABLE = False
    print(f"Warning: Could not import json_repair. Searched in {tools_dir}")
    print("Falling back to basic JSON parsing.")

def extract_keywords(bib_path, top_n=500):
    print(f"Reading {bib_path}...")
    with open(bib_path, 'r', encoding='utf-8') as f:
        db = bibtexparser.load(f)
    
    all_keywords = []
    for entry in db.entries:
        # Check standard fields
        # 'keywords' is standard, 'author_keywords' is common in Scopus/WoS
        kws_list = []
        if 'keywords' in entry and entry['keywords']:
            kws_list.append(entry['keywords'])
        if 'author_keywords' in entry and entry['author_keywords']:
            kws_list.append(entry['author_keywords'])
            
        combined = ";".join(kws_list)
        
        # Split by various delimiters (; or ,)
        # Split by various delimiters (; or , or Chinese equivalents)
        parts = re.split(r'[;；,，]', combined) 
        
        for kw in parts:
            kw = kw.strip()
            # Clean newlines
            kw = kw.replace('\n', ' ')
            if kw:
                all_keywords.append(kw)
    
    counter = Counter(all_keywords)
    print(f"Found {len(counter)} unique keywords.")
    most_common = [k for k, v in counter.most_common(top_n)]
    return most_common

def validate_mapping(mapping, original_keywords):
    """
    验证映射结果是否完整
    返回: (是否完整, 缺失的关键词列表, 警告信息列表)
    """
    warnings = []
    missing = []
    
    # 检查是否有值被截断（以 } 结尾但前面不完整）
    for key, value in mapping.items():
        if isinstance(value, str) and value.rstrip().endswith('}'):
            warnings.append(f"可能的截断值: '{key}' -> '{value}'")
    
    # 检查是否所有原始关键词都有映射
    for kw in original_keywords:
        if kw not in mapping:
            missing.append(kw)
    
    is_complete = len(missing) == 0 and len(warnings) == 0
    return is_complete, missing, warnings


def generate_thesaurus(input_bib, output_json, language='en', top_n=500):
    """
    生成术语词典
    
    重要说明：本工具必须一次性处理所有关键词，不能分批处理。
    原因：分批处理会导致同义词映射不一致。例如：
        - 批次A可能映射: {"人工智能": "AI", "AI": "AI"}
        - 批次B可能映射: {"人工智能": "人工智能", "AI": "人工智能"}
    这样同一个词在不同批次中被映射到不同标准词，破坏了术语归一化的一致性。
    因此，即使关键词数量较多，也必须一次性提交给LLM处理，确保全局一致的映射关系。
    
    Args:
        input_bib: 输入BibTeX文件路径
        output_json: 输出JSON文件路径
        language: 语言 ('en' 或 'cn')
        top_n: 提取前N个关键词
    """
    keywords = extract_keywords(input_bib, top_n)
    
    if not keywords:
        print("No keywords found.")
        return

    print(f"Top {len(keywords)} keywords extracted. Sending to LLM for normalization...")
    
    llm = LLMManager()
    
    # Prompt Engineering
    if language == 'cn':
        system_prompt = """你是一个专业的文献计量学专家。我将提供一组中文（或中英混杂）的学术关键词。
这些关键词主要来源于描述中国研究的文献，因此我需要你将所有的目标词（Value）统一归义为专业的**中文学术术语**。

规则：
1. **统一语言**：所有的 Value 必须是中文（除非是类似 AI, ICU, EHR 这样在中文学术界已作为标准缩写的词，但优先使用“人工智能”、“重症监护病房”等）。
2. **合并同义词**：将英文词（如 'Nursing informatics'）和其中文对应词（如 '护理信息学'）合并到唯一的中文标准词。
3. **术语专业化**：优先参考《中国分类主题词表》或护理学专业术语。例如：'nursing education' -> '护理教育'；'mobile health' -> '移动健康'。
4. **层级统一**：单复数、动名词统一。如 'nurses' 和 'nurse' 统一为 '护士'。
5. **去除杂质**：如果原始词是无意义的词（如 'article', 'review', '指标', '应用'），请将其 Value 设为 null，以便后续剔除。

**重要提示**：
- 确保为每个输入的关键词都提供映射
- 输出必须是完整、合法的 JSON
- 不要截断输出，确保所有关键词都有对应值

输出要求：
输出一个 JSON 对象，Key 是原始词，Value 是清洗后的**中文**标准词。
示例：
{
  "Nursing informatics": "护理信息学",
  "nursing informatics": "护理信息学",
  "AI": "人工智能",
  "Artificial Intelligence": "人工智能",
  "电子病历": "电子病历",
  "article": null
}
确保输出合法的 JSON。
"""
    else:
        system_prompt = """You are an expert in bibliometrics and nursing informatics. I will provide a list of academic keywords from a research dataset.
Please help me clean and normalize them for analysis.
Rules:
1. Merge synonyms: e.g., "EHR", "Electronic Health Records", "electronic medical record" -> "Electronic Health Record".
2. Fix capitalization/plurals: "nurses" -> "Nurse"; "DATA MINING" -> "Data Mining".
3. Use MeSH (Medical Subject Headings) preferred terms where applicable.
4. If a term is in Chinese or another non-English language, TRANSLATE it to the standard English term (e.g., "护理信息学" -> "Nursing Informatics").
5. If a term is already correct/standard, map it to itself (e.g. "Telemedicine": "Telemedicine").

**Important**:
- Ensure EVERY input keyword has a mapping
- Output must be complete, valid JSON
- Do not truncate the output

Output a JSON object where Key is the original term, and Value is the standardized term.
Example:
{
  "EHR": "Electronic Health Record",
  "electronic health records": "Electronic Health Record",
  "covid-19": "COVID-19",
  "护理信息学": "Nursing Informatics"
}
Ensure valid JSON output.
"""

    # Process ALL keywords in a SINGLE batch to ensure consistent mapping
    # 重要：必须一次性处理所有关键词，不能分批
    # 分批会导致同义词映射不一致，破坏术语归一化的准确性
    full_mapping = {}
    total_keywords = len(keywords)
    
    print(f"Processing all {total_keywords} keywords in a single batch...")
    print("Note: Single-batch processing ensures consistent synonym normalization across all keywords.")

    try:
        user_content = json.dumps(keywords, ensure_ascii=False)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Keywords to clean ({len(keywords)} items):\n{user_content}\n\nReturn ONLY the JSON mapping. Ensure ALL keywords are included and synonyms are consistently mapped."}
        ]

        # Use call_llm with increased max_tokens for large keyword lists
        response, provider, model = llm.call_llm(
            messages,
            response_format={"type": "json_object"},
            max_tokens=32000  # Increased to handle larger JSON outputs
        )
        content = response['choices'][0]['message']['content']

        # Parse JSON using repair_and_parse_json if available
        mapping = None
        if JSON_REPAIR_AVAILABLE:
            mapping = repair_and_parse_json(content, source_info="single_batch")
        
        # Fallback to basic parsing if repair failed or not available
        if mapping is None:
            try:
                json_match = re.search(r'\{[\s\S]*\}', content)
                if json_match:
                    mapping = json.loads(json_match.group())
                else:
                    mapping = json.loads(content)
            except json.JSONDecodeError as parse_err:
                print(f"✗ JSON Parse Error: {parse_err}")
                print(f"   Raw Output (first 500 chars): {content[:500]}...")
                print(f"\n⚠️  Warning: Failed to parse LLM output. Saving empty mapping.")
                mapping = {}

        # Extract mapping from nested structure if needed
        if isinstance(mapping, dict) and "mapping" in mapping and isinstance(mapping["mapping"], dict):
            mapping = mapping["mapping"]

        if isinstance(mapping, dict):
            full_mapping.update(mapping)
            print(f"✓ Successfully parsed {len(mapping)} mappings from LLM output")
        else:
            print(f"✗ Warning: LLM returned valid JSON but types were unexpected.")

    except Exception as e:
        print(f"✗ Error processing keywords: {e}")
    
    # Validation
    print(f"\n{'='*60}")
    print("Validation:")
    is_complete, missing, warnings = validate_mapping(full_mapping, keywords)
    
    if missing:
        print(f"⚠️  Missing keywords: {len(missing)}")
        print(f"   Missing keywords will use original values")
        # Fill in missing keywords with original values
        for kw in missing:
            full_mapping[kw] = kw
    
    if warnings:
        print(f"⚠️  Total warnings: {len(warnings)}")
        for w in warnings[:5]:
            print(f"   - {w}")
    
    if is_complete:
        print("✓ All keywords successfully mapped!")
    
    print(f"{'='*60}")
            
    # Save output
    os.makedirs(os.path.dirname(os.path.abspath(output_json)), exist_ok=True)
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(full_mapping, f, ensure_ascii=False, indent=2)
    
    print(f"Done. Thesaurus saved to {output_json}")
    print(f"Total mappings: {len(full_mapping)}")
    print(f"Please review the JSON file manually to correct any AI hallucinations before running the analysis.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Thesaurus for Bibliometric Analysis using LLM")
    parser.add_argument("--input", required=True, help="Input BibTeX file path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    parser.add_argument("--lang", default="en", choices=["en", "cn"], help="Language of references")
    parser.add_argument("--top_n", type=int, default=500, help="Number of top keywords to process")
    # 注意：本工具不支持 batch_size 参数，因为分批处理会导致同义词映射不一致
    # 所有关键词必须一次性处理，以确保全局一致的术语归一化
    
    args = parser.parse_args()
    
    ifWrapper_exists = os.path.exists(args.input)
    if not ifWrapper_exists:
        print(f"Input file not found: {args.input}")
        sys.exit(1)
        
    generate_thesaurus(args.input, args.output, args.lang, args.top_n)
