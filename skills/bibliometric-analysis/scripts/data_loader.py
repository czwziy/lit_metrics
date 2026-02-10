import bibtexparser
import pandas as pd
import re
import json
from typing import List, Dict, Any, Optional


class BibDataLoader:
    def __init__(self, bib_file_path: str, thesaurus_path: Optional[str] = None):
        self.bib_file_path = bib_file_path
        self.entries = []
        self.df = None
        self.thesaurus = self._load_thesaurus(thesaurus_path)
        self.thesaurus_lower = {k.lower(): v for k, v in self.thesaurus.items()} if self.thesaurus else {}
    
    def _load_thesaurus(self, path: Optional[str]) -> Dict[str, Any]:
        """加载词表文件，用于关键词规范化"""
        if not path:
            return {}
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Failed to load thesaurus from {path}: {e}")
            return {}
        
    def load_bib(self) -> List[Dict[str, Any]]:
        with open(self.bib_file_path, 'r', encoding='utf-8') as f:
            bib_db = bibtexparser.load(f)
        self.entries = bib_db.entries
        return self.entries
    
    def parse_authors(self, author_str: str) -> List[str]:
        if not author_str:
            return []
        author_str = author_str.replace('\n', ' ')
        authors = []
        for author in author_str.split(' and '):
            author = author.strip()
            if ',' in author:
                last_name, first_names = author.split(',', 1)
                author_name = f"{first_names.strip()} {last_name.strip()}"
            else:
                author_name = author
            authors.append(author_name)
        return authors
    
    def extract_keywords(self, keywords_str: str) -> List[str]:
        """提取并规范化关键词
        
        规范化流程：
        1. 分割关键词字符串
        2. 清理标点符号和空白
        3. 应用词表映射（大小写不敏感）
        4. 过滤被标记为 null 的停用词
        """
        if not keywords_str:
            return []
        
        keywords = []
        # 预编译清理模式
        clean_pattern = re.compile(r'["\'""''《》]')
        
        # 支持中英文分号或逗号分隔
        split_keywords = re.split(r'[;；,，]', keywords_str)
        
        for kw in split_keywords:
            # Step 1: 清理标点和空白
            kw_clean = clean_pattern.sub('', kw).strip()
            if not kw_clean:
                continue
            
            # Step 2: 应用词表映射（大小写不敏感）
            kw_lower = kw_clean.lower()
            if kw_lower in self.thesaurus_lower:
                mapped = self.thesaurus_lower[kw_lower]
            else:
                # 未在词表中定义的关键词，统一转换为标题格式
                mapped = kw_clean.title()
            
            # Step 3: 过滤停用词（值为 null 的条目）
            if mapped is None:
                continue
            
            # Step 4: 确保是有效的字符串
            if isinstance(mapped, str) and mapped.strip():
                keywords.append(mapped.strip())
        
        return keywords
    
    def clean_abstract(self, abstract: str) -> str:
        if not abstract:
            return ""
        return re.sub(r'\s+', ' ', abstract).strip()
    
    def parse_affiliations(self, affil_str: str) -> List[str]:
        """
        解析单位字符串，支持多单位（分号分隔）
        
        Args:
            affil_str: 单位字符串
            
        Returns:
            单位列表
        """
        if not affil_str or pd.isna(affil_str):
            return []
        
        # 使用分号或逗号分隔多个单位
        affiliations = []
        for affil in re.split(r'[;；]', str(affil_str)):
            affil = affil.strip()
            if affil:
                affiliations.append(affil)
        return affiliations
    
    def parse_references(self, refs_str: str) -> List[str]:
        """
        解析参考文献字段
        
        Args:
            refs_str: 参考文献字符串
            
        Returns:
            参考文献列表
        """
        if not refs_str:
            return []
        
        references = []
        # 支持多种分隔符：分号、换行、数字编号
        # 首先尝试按数字编号分割 (如 [1], [2] 或 1., 2.)
        numbered_split = re.split(r'\[?\d+\]?[.\s]+|\n+', refs_str)
        
        if len(numbered_split) > 1:
            refs_list = numbered_split
        else:
            # 尝试按分号或句号分割
            refs_list = re.split(r'[;；]', refs_str)
        
        for ref in refs_list:
            ref = ref.strip()
            # 清理开头的数字和标点
            ref = re.sub(r'^\[?\d+\]?[.\s]*', '', ref)
            if ref and len(ref) > 10:  # 过滤太短的无效引用
                references.append(ref)
        
        return references
    
    def to_dataframe(self) -> pd.DataFrame:
        if not self.entries:
            self.load_bib()
        
        data = []
        for entry in self.entries:
            journal = entry.get('journal', '') or entry.get('publisher', '') or entry.get('booktitle', '') or 'N/A'
            row = {
                'ID': entry.get('ID', ''),
                'type': entry.get('ENTRYTYPE', ''),
                'title': entry.get('title', ''),
                'year': entry.get('year', ''),
                'author': entry.get('author', ''),
                'affiliations': entry.get('affiliations', '') or entry.get('affiliation', ''),
                'journal': journal,
                'volume': entry.get('volume', ''),
                'number': entry.get('number', entry.get('issue', '')),
                'pages': entry.get('pages', ''),
                'doi': entry.get('doi', ''),
                'keywords': entry.get('keywords', ''),
                'abstract': self.clean_abstract(entry.get('abstract', '')),
                'citations': entry.get('citation_count') or entry.get('TC') or entry.get('times_cited') or entry.get('times-cited') or 0,
                'references': entry.get('references') or entry.get('CR') or entry.get('cited_references') or entry.get('cited-references') or ''
            }
            data.append(row)
        
        self.df = pd.DataFrame(data)
        self._post_process()
        return self.df
    
    def _post_process(self):
        if self.df is None:
            return

        self.df['year'] = pd.to_numeric(self.df['year'], errors='coerce')
        self.df['year'] = self.df['year'].fillna(0).astype(int)
        self.df['authors_list'] = self.df['author'].apply(self.parse_authors)
        self.df['keywords_list'] = self.df['keywords'].apply(self.extract_keywords)
        self.df['references_list'] = self.df['references'].apply(self.parse_references)
        self.df['abstract_word_count'] = self.df['abstract'].apply(lambda x: len(x.split()) if x else 0)
        # 确保 citations 列为数值类型
        self.df['citations'] = pd.to_numeric(self.df['citations'], errors='coerce').fillna(0)
        
        # 解析单位列表（支持多单位）
        self.df['affiliations_list'] = self.df['affiliations'].apply(self.parse_affiliations)
        
    def get_summary(self) -> Dict[str, Any]:
        if self.df is None:
            self.to_dataframe()
        
        summary = {
            'total_publications': len(self.df),
            'year_range': f"{self.df['year'].min()} - {self.df['year'].max()}",
            'unique_authors': len(set([author for authors in self.df['authors_list'] for author in authors])),
            'unique_keywords': len(set([kw for keywords in self.df['keywords_list'] for kw in keywords])),
            'unique_journals': self.df['journal'].nunique(),
            'avg_citations': self.df['citations'].mean() if 'citations' in self.df.columns else 0
        }
        return summary
    
    def save_to_csv(self, output_path: str):
        if self.df is None:
            self.to_dataframe()
        self.df.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"数据已保存到: {output_path}")


if __name__ == "__main__":
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    print(loader.get_summary())
    loader.save_to_csv("refs/bibliometric_data.csv")
