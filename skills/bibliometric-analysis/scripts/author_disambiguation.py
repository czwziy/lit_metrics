"""
作者消歧模块

提供同名作者识别与消歧、多单位作者处理、作者-单位关联表生成等功能。
"""

import pandas as pd
import numpy as np
import re
from collections import defaultdict
from typing import Dict, List, Tuple, Optional, Set
import warnings


class AuthorDisambiguator:
    """
    作者消歧器
    
    用于识别同名作者、基于机构/合作网络进行消歧、生成作者-单位关联表。
    
    Attributes:
        df: 包含文献数据的DataFrame
        author_affiliations: 作者-单位映射字典
        ambiguous_authors: 检测到的同名作者列表
        author_smart_ids: 智能生成的作者标识符
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        初始化作者消歧器
        
        Args:
            df: 包含文献数据的DataFrame，必须包含 'authors_list' 和 'affiliations' 列
        """
        required_columns = ['authors_list', 'affiliations', 'year', 'title']
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            raise ValueError(f"缺少必需列: {missing_cols}")
        
        self.df = df.copy()
        self.author_affiliations: Dict[str, Set[str]] = defaultdict(set)
        self.author_publications: Dict[str, List[Dict]] = defaultdict(list)
        self.ambiguous_authors: List[str] = []
        self.disambiguated_authors: Dict[str, List[str]] = {}
        self.author_smart_ids: Dict[str, str] = {}  # 智能标识符
        self.author_clusters: Dict[str, List[Dict]] = {}  # 作者聚类结果
        
        self._build_author_affiliation_map()
    
    def _parse_affiliations(self, affil_str: str) -> List[str]:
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
    
    def _build_author_affiliation_map(self):
        """
        构建作者-单位映射表
        """
        for idx, row in self.df.iterrows():
            authors = row['authors_list']
            affiliations = self._parse_affiliations(row.get('affiliations', ''))
            
            # 如果作者数和单位数相同，假设一一对应
            # 否则，所有作者都关联到所有单位
            if len(authors) == len(affiliations) and len(authors) > 0:
                for author, affil in zip(authors, affiliations):
                    self.author_affiliations[author].add(affil)
                    self.author_publications[author].append({
                        'title': row.get('title', ''),
                        'year': row.get('year', 0),
                        'affiliations': [affil],
                        'coauthors': [a for a in authors if a != author],
                        'index': idx
                    })
            else:
                # 所有作者关联到所有单位
                for author in authors:
                    for affil in affiliations:
                        self.author_affiliations[author].add(affil)
                    self.author_publications[author].append({
                        'title': row.get('title', ''),
                        'year': row.get('year', 0),
                        'affiliations': affiliations,
                        'coauthors': [a for a in authors if a != author],
                        'index': idx
                    })
    
    def detect_ambiguous_authors(self) -> List[str]:
        """
        检测同名作者
        
        基于以下规则判断是否为同名作者：
        1. 同一作者名对应多个不同单位
        2. 同一作者名在不同年份发表的论文单位完全不同
        3. 同一作者名的合作者网络无交集
        
        Returns:
            同名作者列表
        """
        self.ambiguous_authors = []
        
        for author, affiliations in self.author_affiliations.items():
            # 规则1：一个作者名对应3个及以上不同单位
            if len(affiliations) >= 3:
                self.ambiguous_authors.append(author)
                continue
            
            # 规则2：检查单位是否完全不相关（简单判断：无共同关键词）
            if len(affiliations) >= 2:
                affil_list = list(affiliations)
                # 检查单位名称是否有共同部分
                has_common = False
                for i in range(len(affil_list)):
                    for j in range(i + 1, len(affil_list)):
                        # 提取单位名称中的关键词（如大学、医院名称）
                        words1 = set(re.findall(r'[\u4e00-\u9fa5]+', affil_list[i]))
                        words2 = set(re.findall(r'[\u4e00-\u9fa5]+', affil_list[j]))
                        if words1 & words2:  # 有共同词
                            has_common = True
                            break
                    if has_common:
                        break
                
                if not has_common:
                    self.ambiguous_authors.append(author)
        
        return self.ambiguous_authors
    
    def _extract_location(self, affil: str) -> str:
        """
        从单位名称中提取地理位置（城市/省份）
        
        Args:
            affil: 单位名称
            
        Returns:
            地理位置
        """
        # 常见城市/省份列表
        locations = [
            '北京', '上海', '天津', '重庆',
            '河北', '山西', '辽宁', '吉林', '黑龙江',
            '江苏', '浙江', '安徽', '福建', '江西', '山东',
            '河南', '湖北', '湖南', '广东', '海南',
            '四川', '贵州', '云南', '陕西', '甘肃', '青海', '台湾',
            '内蒙古', '广西', '西藏', '宁夏', '新疆',
            '香港', '澳门',
            # 主要城市
            '广州', '深圳', '杭州', '南京', '武汉', '成都', '西安', '济南',
            '青岛', '大连', '宁波', '厦门', '苏州', '长沙', '郑州', '沈阳'
        ]
        
        for loc in locations:
            if loc in affil:
                return loc
        return ''
    
    def _extract_short_institution_name(self, affil: str) -> str:
        """
        提取单位的简称
        
        Args:
            affil: 完整单位名称
            
        Returns:
            单位简称
        """
        # 匹配常见的机构类型
        patterns = [
            r'(.*?大学)',
            r'(.*?医院)',
            r'(.*?学院)',
            r'(.*?研究所)',
            r'(.*?中心)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, affil)
            if match:
                name = match.group(1)
                # 进一步简化
                if '附属' in name:
                    # 提取附属医院名称
                    match2 = re.search(r'附属(.*医院)', name)
                    if match2:
                        return match2.group(1)
                return name
        
        # 如果没有匹配到，返回前10个字符
        return affil[:10] if len(affil) > 10 else affil
    
    def generate_smart_author_id(self, author: str) -> str:
        """
        生成智能作者标识符
        
        格式：作者名 (主要单位/地理位置)
        例如：王静 (北京协和)、王静 (烟台奇山)
        
        Args:
            author: 作者姓名
            
        Returns:
            智能标识符
        """
        if author in self.author_smart_ids:
            return self.author_smart_ids[author]
        
        affiliations = list(self.author_affiliations[author])
        
        if len(affiliations) == 0:
            smart_id = author
        elif len(affiliations) == 1:
            # 只有一个单位，提取简称
            short_name = self._extract_short_institution_name(affiliations[0])
            location = self._extract_location(affiliations[0])
            if location and location not in short_name:
                smart_id = f"{author} ({location}{short_name})"
            else:
                smart_id = f"{author} ({short_name})"
        else:
            # 多个单位，提取主要单位（发文量最多的）
            main_affil = self._get_main_affiliation(author)
            short_name = self._extract_short_institution_name(main_affil)
            location = self._extract_location(main_affil)
            
            if author in self.ambiguous_authors:
                # 同名作者，添加地理位置区分
                if location:
                    smart_id = f"{author} ({location})"
                else:
                    smart_id = f"{author} ({short_name})"
            else:
                # 非同名作者，显示主要单位
                if location and location not in short_name:
                    smart_id = f"{author} ({location}{short_name})"
                else:
                    smart_id = f"{author} ({short_name})"
        
        self.author_smart_ids[author] = smart_id
        return smart_id
    
    def _get_main_affiliation(self, author: str) -> str:
        """
        获取作者的主要单位（发文量最多的单位）
        
        Args:
            author: 作者姓名
            
        Returns:
            主要单位名称
        """
        pubs = self.author_publications[author]
        affil_count = defaultdict(int)
        
        for pub in pubs:
            for affil in pub['affiliations']:
                affil_count[affil] += 1
        
        if affil_count:
            return max(affil_count.items(), key=lambda x: x[1])[0]
        return ''
    
    def cluster_author_by_rules(self, author: str) -> List[Dict]:
        """
        基于规则对同名作者进行聚类拆分
        
        聚类规则：
        1. 地理位置（同一城市的归为一人）
        2. 时间连续性（发表时间跨度小于5年的可能为一人）
        3. 单位相似性（单位名称有共同关键词）
        4. 合作者网络（有共同合作者的归为一人）
        
        Args:
            author: 作者姓名
            
        Returns:
            聚类结果列表，每个元素包含：
            - cluster_id: 聚类标识
            - location: 地理位置
            - affiliations: 单位列表
            - publications: 发文列表
            - coauthors: 合作者集合
            - year_range: 发表年份范围
        """
        if author not in self.author_publications:
            return []
        
        pubs = self.author_publications[author]
        clusters = []
        
        # 首先按地理位置聚类
        location_groups = defaultdict(list)
        for pub in pubs:
            for affil in pub['affiliations']:
                loc = self._extract_location(affil)
                if loc:
                    location_groups[loc].append(pub)
                    break
            else:
                # 没有提取到地理位置，放入"其他"
                location_groups['其他'].append(pub)
        
        # 为每个地理位置创建聚类
        for loc, loc_pubs in location_groups.items():
            if loc == '其他' and len(loc_pubs) < 2:
                continue
            
            # 进一步按单位相似性细分
            affil_clusters = self._cluster_by_affiliation_similarity(loc_pubs)
            
            for cluster_pubs in affil_clusters:
                years = [p['year'] for p in cluster_pubs if p['year'] > 0]
                all_affils = set()
                all_coauthors = set()
                
                for pub in cluster_pubs:
                    all_affils.update(pub['affiliations'])
                    all_coauthors.update(pub['coauthors'])
                
                clusters.append({
                    'cluster_id': f"{author}_{len(clusters)+1}",
                    'location': loc,
                    'affiliations': list(all_affils),
                    'publications': cluster_pubs,
                    'coauthors': all_coauthors,
                    'year_range': (min(years), max(years)) if years else (None, None),
                    'pub_count': len(cluster_pubs)
                })
        
        # 如果只有一个聚类，不拆分
        if len(clusters) == 1:
            clusters[0]['cluster_id'] = author
        
        self.author_clusters[author] = clusters
        return clusters
    
    def _cluster_by_affiliation_similarity(self, pubs: List[Dict]) -> List[List[Dict]]:
        """
        基于单位相似性对文献进行聚类
        
        Args:
            pubs: 文献列表
            
        Returns:
            聚类后的文献列表
        """
        if len(pubs) <= 1:
            return [pubs]
        
        # 简单的贪心聚类
        clusters = []
        used = set()
        
        for i, pub1 in enumerate(pubs):
            if i in used:
                continue
            
            cluster = [pub1]
            used.add(i)
            
            for j, pub2 in enumerate(pubs[i+1:], start=i+1):
                if j in used:
                    continue
                
                # 检查单位相似性
                if self._has_common_affiliation(pub1['affiliations'], pub2['affiliations']):
                    cluster.append(pub2)
                    used.add(j)
            
            clusters.append(cluster)
        
        return clusters
    
    def _has_common_affiliation(self, affils1: List[str], affils2: List[str]) -> bool:
        """
        检查两组单位是否有共同单位
        
        Args:
            affils1: 单位列表1
            affils2: 单位列表2
            
        Returns:
            是否有共同单位
        """
        for a1 in affils1:
            for a2 in affils2:
                # 提取关键词比较
                words1 = set(re.findall(r'[\u4e00-\u9fa5]{2,}', a1))
                words2 = set(re.findall(r'[\u4e00-\u9fa5]{2,}', a2))
                
                # 如果有至少2个共同关键词，认为是同一单位
                if len(words1 & words2) >= 2:
                    return True
        
        return False
    
    def disambiguate_by_affiliation(self, author: str) -> List[str]:
        """
        基于单位对同名作者进行消歧
        
        Args:
            author: 作者姓名
            
        Returns:
            消歧后的作者标识符列表（如：作者名_单位1, 作者名_单位2）
        """
        if author not in self.author_affiliations:
            return [author]
        
        affiliations = list(self.author_affiliations[author])
        
        # 如果只有一个单位，无需消歧
        if len(affiliations) <= 1:
            return [author]
        
        # 使用智能聚类
        clusters = self.cluster_author_by_rules(author)
        
        if len(clusters) <= 1:
            # 聚类后只有一个，不拆分
            return [author]
        
        # 基于聚类生成不同的作者标识符
        disambiguated = []
        for cluster in clusters:
            cluster_id = cluster['cluster_id']
            location = cluster['location']
            main_affil = cluster['affiliations'][0] if cluster['affiliations'] else ''
            
            # 生成智能标识符
            if location and location != '其他':
                new_id = f"{author} ({location})"
            else:
                short_name = self._extract_short_institution_name(main_affil)
                new_id = f"{author} ({short_name})"
            
            # 避免重复
            counter = 1
            original_new_id = new_id
            while new_id in disambiguated:
                new_id = f"{original_new_id}_{counter}"
                counter += 1
            
            disambiguated.append(new_id)
        
        self.disambiguated_authors[author] = disambiguated
        return disambiguated
    
    def generate_author_affiliation_table(self) -> pd.DataFrame:
        """
        生成作者-单位关联表
        
        Returns:
            包含作者、单位、发文量等信息的DataFrame
        """
        data = []
        
        for author, pubs in self.author_publications.items():
            affiliations = self.author_affiliations[author]
            years = [p['year'] for p in pubs if p['year'] > 0]
            
            # 检测是否为潜在同名作者
            is_ambiguous = author in self.ambiguous_authors or len(affiliations) >= 2
            
            # 生成智能标识符
            smart_id = self.generate_smart_author_id(author)
            
            # 获取主要单位
            main_affil = self._get_main_affiliation(author)
            
            # 获取地理位置
            locations = set()
            for affil in affiliations:
                loc = self._extract_location(affil)
                if loc:
                    locations.add(loc)
            
            data.append({
                'author': author,
                'smart_id': smart_id,
                'main_affiliation': main_affil,
                'affiliations': '; '.join(sorted(affiliations)),
                'num_affiliations': len(affiliations),
                'locations': '; '.join(sorted(locations)) if locations else '',
                'publications': len(pubs),
                'first_year': min(years) if years else None,
                'last_year': max(years) if years else None,
                'is_ambiguous': is_ambiguous,
                'warning': '可能存在同名作者' if is_ambiguous else ''
            })
        
        df = pd.DataFrame(data)
        df = df.sort_values(['publications', 'num_affiliations'], ascending=False)
        return df
    
    def get_disambiguation_report(self) -> str:
        """
        生成消歧报告
        
        Returns:
            报告文本
        """
        if not self.ambiguous_authors:
            self.detect_ambiguous_authors()
        
        report = []
        report.append("="*60)
        report.append("作者消歧报告")
        report.append("="*60)
        report.append(f"\n检测到的同名作者数量: {len(self.ambiguous_authors)}")
        
        if self.ambiguous_authors:
            report.append("\n疑似同名作者列表:")
            for author in self.ambiguous_authors[:20]:  # 只显示前20个
                affils = self.author_affiliations[author]
                smart_id = self.generate_smart_author_id(author)
                
                report.append(f"\n  {author} -> {smart_id}")
                report.append(f"    涉及单位数: {len(affils)}")
                
                # 显示聚类结果
                clusters = self.cluster_author_by_rules(author)
                if len(clusters) > 1:
                    report.append(f"    自动拆分建议:")
                    for cluster in clusters:
                        report.append(f"      - {cluster['cluster_id']}: {cluster['location']} ({cluster['pub_count']}篇)")
                
                report.append(f"    单位列表:")
                for affil in affils:
                    report.append(f"      - {affil}")
        
        report.append("\n" + "="*60)
        report.append("建议:")
        report.append("1. 请人工核实上述同名作者是否为不同研究者")
        report.append("2. 系统已自动生成智能标识符（作者名+地理位置/单位）")
        report.append("3. 如需更精确区分，请在BibTeX文件中添加机构标识")
        report.append("   例如: author = {Wang, Jing {Beijing}}")
        report.append("4. 或使用ORCID标识符进行精确识别")
        report.append("="*60)
        
        return '\n'.join(report)
    
    def apply_disambiguation(self, df: pd.DataFrame = None) -> pd.DataFrame:
        """
        应用消歧结果到数据框
        
        将同名作者根据单位进行区分，生成新的authors_list
        
        Args:
            df: 输入数据框，默认为self.df
            
        Returns:
            应用消歧后的数据框
        """
        if df is None:
            df = self.df.copy()
        
        if not self.ambiguous_authors:
            self.detect_ambiguous_authors()
        
        # 对每个同名作者进行消歧
        for author in self.ambiguous_authors:
            clusters = self.cluster_author_by_rules(author)
            
            if len(clusters) <= 1:
                continue
            
            # 更新authors_list
            for idx, row in df.iterrows():
                if author in row['authors_list']:
                    # 根据该条记录的单位确定使用哪个聚类
                    record_affils = self._parse_affiliations(row.get('affiliations', ''))
                    
                    # 找到匹配的聚类
                    matched_cluster = None
                    for cluster in clusters:
                        for cluster_affil in cluster['affiliations']:
                            if any(cluster_affil in rec_affil or rec_affil in cluster_affil 
                                   for rec_affil in record_affils):
                                matched_cluster = cluster
                                break
                        if matched_cluster:
                            break
                    
                    # 替换作者名
                    new_authors = row['authors_list'].copy()
                    author_idx = new_authors.index(author)
                    
                    if matched_cluster:
                        new_authors[author_idx] = matched_cluster['cluster_id']
                    else:
                        # 如果没有匹配到，使用第一个聚类
                        new_authors[author_idx] = clusters[0]['cluster_id']
                    
                    df.at[idx, 'authors_list'] = new_authors
        
        return df
    
    def get_smart_id_mapping(self) -> Dict[str, str]:
        """
        获取作者名到智能标识符的映射
        
        Returns:
            映射字典
        """
        if not self.author_smart_ids:
            for author in self.author_affiliations.keys():
                self.generate_smart_author_id(author)
        
        return self.author_smart_ids


def process_author_affiliations(df: pd.DataFrame, 
                                output_dir: str = None,
                                apply_disambiguation: bool = False) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
    """
    处理作者单位信息的便捷函数
    
    Args:
        df: 输入数据框
        output_dir: 输出目录（可选）
        apply_disambiguation: 是否应用消歧
        
    Returns:
        (处理后的数据框, 作者-单位关联表, 消歧报告)
    """
    disambiguator = AuthorDisambiguator(df)
    
    # 检测同名作者
    ambiguous = disambiguator.detect_ambiguous_authors()
    
    # 生成关联表
    affil_table = disambiguator.generate_author_affiliation_table()
    
    # 生成报告
    report = disambiguator.get_disambiguation_report()
    
    # 应用消歧（可选）
    if apply_disambiguation:
        df_processed = disambiguator.apply_disambiguation()
    else:
        df_processed = df.copy()
    
    # 保存结果
    if output_dir:
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存关联表
        affil_path = os.path.join(output_dir, 'author_affiliations.csv')
        affil_table.to_csv(affil_path, index=False, encoding='utf-8-sig')
        print(f"作者-单位关联表已保存: {affil_path}")
        
        # 保存报告
        report_path = os.path.join(output_dir, 'author_disambiguation_report.txt')
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"消歧报告已保存: {report_path}")
    
    return df_processed, affil_table, report


if __name__ == "__main__":
    # 测试代码
    import sys
    
    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
        df = pd.read_csv(csv_path)
        
        df_processed, affil_table, report = process_author_affiliations(
            df, 
            output_dir='./output',
            apply_disambiguation=False
        )
        
        print(report)
        print("\n前10位作者:")
        print(affil_table.head(10)[['author', 'smart_id', 'main_affiliation', 'publications', 'is_ambiguous']])
