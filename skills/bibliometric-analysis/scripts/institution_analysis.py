import pandas as pd
import matplotlib.pyplot as plt
from collections import Counter
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import re
from config import get_config


class InstitutionAnalyzer:
    """机构分析器"""
    
    def __init__(self, df: pd.DataFrame) -> None:
        """
        初始化机构分析器
        
        Args:
            df: 包含文献数据的DataFrame
        """
        self.df: pd.DataFrame = df
        self.institution_stats: Optional[pd.DataFrame] = None
        
    def normalize_institution(self, name: str) -> str:
        """
        标准化机构名称
        
        从右往左扫描，按优先级截取主体机构，并过滤噪音。
        
        Args:
            name: 原始机构名称
            
        Returns:
            标准化后的机构名称
        """
        if not name:
            return ""
        name = name.strip()
        
        # 0. 噪音黑名单 - 使用配置
        config = get_config()
        blacklist = config.institution.blacklist
        
        # 如果配置为空，使用默认 (虽然后备代码不应该依赖这里的默认，但为了稳健)
        if not blacklist:
            blacklist = [
                'LLC', 'LTD', 'INC', 'USA', 'UK', 'CHINA', 'CO.', 'CORP', 
                'LIMITED', 'PROVINCE', 'CITY'
            ]
            
        if name.upper().strip('.') in [b.upper() for b in blacklist]:
            return ""

        # 1. 截取逻辑
        result = name
        if '医院' in name:
            pos = name.rfind('医院')
            result = name[:pos+2]
        elif 'Hospital' in name:
            pos = name.rfind('Hospital')
            result = name[:pos+8]
        elif '研究院' in name or '研究所' in name or '中心' in name:
            for m in ['研究院', '研究所', '中心']:
                if m in name:
                    pos = name.rfind(m)
                    result = name[:pos+len(m)]
                    break
        elif 'Institute' in name or 'Center' in name:
            for m in ['Institute', 'Center']:
                if m in name:
                    pos = name.rfind(m)
                    result = name[:pos+len(m)]
                    break
        elif '大学' in name:
            pos = name.rfind('大学')
            result = name[:pos+2]
        elif 'University' in name:
            pos = name.rfind('University')
            result = name[:pos+10]
        elif '学院' in name or '学校' in name or '院校' in name:
            for m in ['学院', '学校', '院校']:
                if m in name:
                    pos = name.rfind(m)
                    result = name[:pos+len(m)]
                    break

        # --- 增加验证：防止截取出无意义的通用词 ---
        generic_terms = set(config.institution.generic_terms)
        if not generic_terms:
            generic_terms = {'University', 'The University', 'College', 'School', 'Institute', 'Center', 'Hospital'}
            
        if result.strip() in generic_terms:
            # 如果截取后只剩下一个通用词，说明可能原文格式特殊，返回原词或更长的一段
            return name
        
        # 如果是纯英文且长度极短 (如 LLC.) 或者是纯数字/符号，剔除
        if len(result) < 4 and not re.search(r'[\u4e00-\u9fff]', result):
            return ""
            
        return result.strip()

    def extract_institutions(self, row: pd.Series) -> List[str]:
        """
        从行数据中提取机构信息
        
        Args:
            row: DataFrame的一行数据
            
        Returns:
            机构名称列表
        """
        institutions: List[str] = []
        # 1. 优先从 affiliations 列读取 (这是 data_loader 从 BibTeX 提取的)
        aff = row.get('affiliations', '')
        if aff:
            parts = re.split(r'[;；]', str(aff))
            for p in parts:
                p = p.strip()
                if p:
                    norm = self.normalize_institution(p)
                    if norm:
                        institutions.append(norm)
        
        # 2. 如果 affiliations 为空，尝试从 author 字段提取 (Scopus 样式)
        if not institutions:
            author_str = row.get('author', '')
            if author_str and '{' in author_str:
                parts = author_str.split('{')
                for part in parts:
                    if '}' in part:
                        inst = part.split('}')[0].strip()
                        norm = self.normalize_institution(inst)
                        if norm:
                            institutions.append(norm)
        
        return list(set(institutions))
    
    def extract_countries(self, row: pd.Series) -> List[str]:
        """
        从行数据中提取国家信息
        
        Args:
            row: DataFrame的一行数据
            
        Returns:
            国家名称列表
        """
        countries: List[str] = []
        # 从 affiliations 或 author 寻找国家关键词
        search_text = f"{row.get('affiliations', '')} {row.get('author', '')}".lower()
        
        country_keywords: Dict[str, List[str]] = {
            'china': ['china', '中国', 'taiwan', 'hong kong', 'macau'],
            'usa': ['usa', 'united states'],
            'uk': ['uk', 'united kingdom', 'england', 'scotland'],
            'australia': ['australia'],
            'canada': ['canada'],
            'germany': ['germany'],
            'japan': ['japan'],
            # ... 可继续补充
        }
        
        for country, keys in country_keywords.items():
            for k in keys:
                if k in search_text:
                    countries.append(country)
                    break
        
        return list(set(countries))
    
    def analyze_institutions(self, top_n: int = 20) -> pd.DataFrame:
        """
        分析机构发文量
        
        Args:
            top_n: 返回前N个机构
            
        Returns:
            机构统计DataFrame
        """
        all_institutions: List[str] = []
        
        for _, row in self.df.iterrows():
            insts = self.extract_institutions(row)
            all_institutions.extend(insts)
        
        if not all_institutions:
            print("未检测到机构信息，请检查数据格式")
            return pd.DataFrame()
        
        inst_counter = Counter(all_institutions)
        
        self.institution_stats = pd.DataFrame([
            {'institution': inst, 'publications': count}
            for inst, count in inst_counter.most_common(top_n)
        ])
        
        return self.institution_stats
    
    def analyze_countries(self, top_n: int = 20) -> pd.DataFrame:
        """
        分析国家发文量
        
        Args:
            top_n: 返回前N个国家
            
        Returns:
            国家统计DataFrame
        """
        all_countries: List[str] = []
        
        for _, row in self.df.iterrows():
            countries = self.extract_countries(row)
            all_countries.extend(countries)
        
        if not all_countries:
            print("未检测到国家信息，请检查数据格式")
            return pd.DataFrame()
        
        country_counter = Counter(all_countries)
        
        country_stats = pd.DataFrame([
            {'country': country, 'publications': count}
            for country, count in country_counter.most_common(top_n)
        ])
        
        return country_stats
    
    def plot_top_institutions(self, output_path: Optional[str] = None, 
                              figsize: Tuple[int, int] = (12, 8), 
                              top_n: int = 15) -> None:
        """
        绘制Top机构发文量图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示前N个机构
        """
        inst_df = self.analyze_institutions(top_n)
        
        if inst_df.empty:
            print("无法绘制机构图表（数据为空）")
            return
        
        plt.figure(figsize=figsize)
        
        colors = plt.cm.viridis(np.linspace(0, 0.8, len(inst_df)))
        
        bars = plt.barh(range(len(inst_df)), inst_df['publications'],
                       color=colors, edgecolor='navy')
        
        plt.yticks(range(len(inst_df)), inst_df['institution'])
        plt.xlabel('发文量', fontsize=12)
        plt.ylabel('机构', fontsize=12)
        plt.title(f'Top {top_n} 研究机构', fontsize=14, fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        
        for i, (bar, count) in enumerate(zip(bars, inst_df['publications'])):
            plt.text(count + 0.1, i, str(count), 
                    va='center', fontsize=10, fontweight='bold')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def plot_top_countries(self, output_path: Optional[str] = None, 
                           figsize: Tuple[int, int] = (12, 8), 
                           top_n: int = 15) -> None:
        """
        绘制Top国家发文量图
        
        Args:
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示前N个国家
        """
        country_df = self.analyze_countries(top_n)
        
        if country_df.empty:
            print("无法绘制国家图表（数据为空）")
            return
        
        plt.figure(figsize=figsize)
        
        colors = plt.cm.tab20(range(len(country_df)))
        
        bars = plt.barh(range(len(country_df)), country_df['publications'],
                       color=colors, edgecolor='navy')
        
        plt.yticks(range(len(country_df)), country_df['country'])
        plt.xlabel('发文量', fontsize=12)
        plt.ylabel('国家/地区', fontsize=12)
        plt.title(f'Top {top_n} 国家/地区', fontsize=14, fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        
        for i, (bar, count) in enumerate(zip(bars, country_df['publications'])):
            plt.text(count + 0.1, i, str(count), 
                    va='center', fontsize=10, fontweight='bold')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def print_report(self, top_n: int = 20) -> None:
        """
        打印机构/国家分析报告
        
        Args:
            top_n: 显示前N个机构/国家
        """
        print("="*60)
        print("机构/国家分析报告")
        print("="*60)
        
        inst_df = self.analyze_institutions(top_n)
        if not inst_df.empty:
            print(f"\nTop {top_n} 研究机构:")
            print(inst_df.to_string(index=False))
        else:
            print("\n未检测到机构信息")
        
        country_df = self.analyze_countries(top_n)
        if not country_df.empty:
            print(f"\nTop {top_n} 国家/地区:")
            print(country_df.to_string(index=False))
        else:
            print("\n未检测到国家信息")


if __name__ == "__main__":
    from data_loader import BibDataLoader
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = InstitutionAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_top_institutions("refs/plots/top_institutions.png", top_n=15)
    analyzer.plot_top_countries("refs/plots/top_countries.png", top_n=15)
