import os
import re
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from collections import Counter
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
from wordcloud import WordCloud
import matplotlib.patches as mpatches

from config import get_config
from utils import calculate_node_positions
from visualizer import NetworkVisualizer



# 尝试导入Louvain聚类
try:
    import community.community_louvain as community_louvain
    LOUVAIN_AVAILABLE = True
except ImportError:
    LOUVAIN_AVAILABLE = False


class KeywordAnalyzer:
    def __init__(self, df: pd.DataFrame, thesaurus_path: str = None):
        """关键词分析器
        
        注意：关键词规范化已在数据加载阶段完成，此处直接使用规范化后的数据
        """
        self.df = df
        self.keyword_stats = None
        self.cooccurrence_matrix = None
        self.visualizer = NetworkVisualizer()

    def analyze_keyword_frequency(self, top_n: int = 30) -> pd.DataFrame:
        """分析关键词频率
        
        直接使用已规范化的 keywords_list 数据
        """
        all_keywords = []
        for keywords in self.df['keywords_list']:
            all_keywords.extend(keywords)
        
        keyword_counter = Counter(all_keywords)
        
        self.keyword_stats = pd.DataFrame([
            {'keyword': kw, 'frequency': count}
            for kw, count in keyword_counter.most_common(top_n)
        ])
        
        return self.keyword_stats
    
    def build_cooccurrence_network(self, min_frequency: int = 5) -> nx.Graph:
        """构建关键词共现网络
        
        直接使用已规范化的 keywords_list 数据
        """
        # 直接使用已规范化的关键词列表
        normalized_docs = list(self.df['keywords_list'])

        freq_dict = {}
        for keywords in normalized_docs:
            for kw in keywords:
                freq_dict[kw] = freq_dict.get(kw, 0) + 1
        
        frequent_keywords = {kw for kw, freq in freq_dict.items() if freq >= min_frequency}
        
        G = nx.Graph()
        
        for keywords in normalized_docs:
            frequent_in_doc = [kw for kw in keywords if kw in frequent_keywords]
            # Deduplicate per doc to avoid self-loops or multi-edges for same term appearing twice
            frequent_in_doc = sorted(list(set(frequent_in_doc))) 
            
            for i, kw1 in enumerate(frequent_in_doc):
                for j, kw2 in enumerate(frequent_in_doc):
                    if i < j:
                        if G.has_edge(kw1, kw2):
                            G[kw1][kw2]['weight'] += 1
                        else:
                            G.add_edge(kw1, kw2, weight=1)
        
        self.cooccurrence_matrix = G
        return G
    
    def detect_burst_keywords(self, window_size: int = 3) -> pd.DataFrame:
        """检测突现关键词
        
        直接使用已规范化的 keywords_list 数据
        """
        keyword_year_counts = {}
        
        for idx, row in self.df.iterrows():
            year = int(row['year'])
            # 直接使用已规范化的关键词
            for kw in row['keywords_list']:
                if kw not in keyword_year_counts:
                    keyword_year_counts[kw] = {}
                keyword_year_counts[kw][year] = keyword_year_counts[kw].get(year, 0) + 1
        
        burst_info = []
        
        for kw, year_counts in keyword_year_counts.items():
            if len(year_counts) < window_size:
                continue
            
            years = sorted(year_counts.keys())
            counts = [year_counts[y] for y in years]
            
            if len(years) < window_size:
                continue
            
            for i in range(len(years) - window_size + 1):
                window_counts = counts[i:i+window_size]
                
                # Use scalar conversion to avoid numpy ambiguity
                window_avg = float(sum(window_counts)) / window_size
                
                before_avg = float(sum(counts[:i])) / i if i > 0 else 0.0
                after_avg = float(sum(counts[i+window_size:])) / (len(counts) - i - window_size) if i + window_size < len(counts) else 0.0
                
                burst_score = window_avg - max(before_avg, after_avg)
                
                if burst_score > 0 and window_avg >= 2:
                    burst_info.append({
                        'keyword': kw,
                        'burst_year_start': years[i],
                        'burst_year_end': years[i + window_size - 1],
                        'burst_score': burst_score,
                        'burst_avg': window_avg
                    })
        
        burst_df = pd.DataFrame(burst_info)
        if len(burst_df) > 0:
            burst_df = burst_df.sort_values('burst_score', ascending=False).reset_index(drop=True)
        
        return burst_df
    
    def plot_top_keywords(self, output_path: str = None, figsize=(12, 8), top_n: int = 20):
        if self.keyword_stats is None or len(self.keyword_stats) != top_n:
            self.analyze_keyword_frequency(top_n)
        
        plt.figure(figsize=figsize)
        
        colors = plt.cm.viridis(np.linspace(0, 0.8, len(self.keyword_stats)))
        
        bars = plt.barh(range(len(self.keyword_stats)), 
                        self.keyword_stats['frequency'],
                        color=colors, edgecolor='navy')
        
        plt.yticks(range(len(self.keyword_stats)), 
                  self.keyword_stats['keyword'])
        plt.xlabel('出现频次', fontsize=12)
        plt.ylabel('关键词', fontsize=12)
        plt.title(f'Top {top_n} 高频关键词', fontsize=14, fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        
        for i, (bar, count) in enumerate(zip(bars, self.keyword_stats['frequency'])):
            plt.text(count + 0.1, i, str(count), 
                    va='center', fontsize=10, fontweight='bold')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def _get_font_path(self) -> Optional[str]:
        """
        获取中文字体路径
        
        Returns:
            字体文件路径，如果找不到则返回None
        """
        # 使用config中的FontManager
        config = get_config()
        font_manager = config.font_manager
        
        # 尝试获取可用字体路径
        font_path = font_manager.get_available_font_path()
        if font_path:
            return font_path
        
        # 备选方案：直接尝试常见字体路径
        fallback_paths = [
            'C:/Windows/Fonts/simhei.ttf',
            'C:/Windows/Fonts/msyh.ttc',
            'C:/Windows/Fonts/simsun.ttc',
            'C:/Windows/Fonts/Microsoft YaHei.ttf',
        ]
        
        for path in fallback_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def plot_keyword_wordcloud(self, output_path: str = None, figsize=(12, 8)):
        if self.keyword_stats is None:
            self.analyze_keyword_frequency(100)
        
        word_freq_dict = dict(zip(self.keyword_stats['keyword'], 
                                  self.keyword_stats['frequency']))
        
        plt.figure(figsize=figsize)
        
        # 获取字体路径
        font_path = self._get_font_path()
        
        # 配置WordCloud参数
        wc_params = {
            'width': 800, 
            'height': 600, 
            'background_color': 'white',
            'colormap': 'viridis',
            'max_words': 100,
            'relative_scaling': 0.5
        }
        
        # 如果找到中文字体，使用它
        if font_path:
            wc_params['font_path'] = font_path
        else:
            print("警告: 未找到中文字体，词云可能无法正确显示中文")
            
        try:
            wordcloud = WordCloud(**wc_params).generate_from_frequencies(word_freq_dict)
            plt.imshow(wordcloud, interpolation='bilinear')
            plt.axis('off')
            plt.title('关键词云图', fontsize=14, fontweight='bold', pad=20)
            
            if output_path:
                plt.savefig(output_path, dpi=300, bbox_inches='tight')
                print(f"图表已保存: {output_path}")
        except Exception as e:
            print(f"警告: 词云生成失败 ({str(e)})。这通常是由于 wordcloud 库与 Pillow 版本不兼容导致的。跳过词云绘制。")
        plt.close()
    
    
    def perform_clustering(self, G: nx.Graph) -> Dict[int, List[str]]:
        """执行Louvain聚类并返回聚类结果"""
        clusters = {}
        if not LOUVAIN_AVAILABLE:
            print("  Warning: Louvain not available, skipping clustering.")
            return clusters
            
        try:
            partition = community_louvain.best_partition(G, random_state=42)
            # Add cluster info to nodes
            nx.set_node_attributes(G, partition, 'group')
            
            for node, cluster_id in partition.items():
                if cluster_id not in clusters:
                    clusters[cluster_id] = []
                clusters[cluster_id].append(node)
                
            return clusters
        except Exception as e:
            print(f"  Warning: Louvain clustering failed ({e})")
            return {}

    def get_clustering_overview(self, min_frequency: int = 5) -> Dict[str, Any]:
        """获取聚类分析摘要"""
        if self.cooccurrence_matrix is None:
            self.build_cooccurrence_network(min_frequency)
        G = self.cooccurrence_matrix
        
        clusters = self.perform_clustering(G)
        if not clusters:
            return {}
            
        # 整理聚类信息: 按大小排序
        sorted_clusters = sorted(clusters.items(), key=lambda x: len(x[1]), reverse=True)
        degrees = dict(G.degree())
        
        cluster_info = []
        for cid, nodes in sorted_clusters:
            # 找出每组中度数最高的词作为标签
            top_kw = sorted(nodes, key=lambda n: degrees.get(n, 0), reverse=True)[:5]
            cluster_info.append({
                'id': cid,
                'size': len(nodes),
                'top_keywords': top_kw,
                'label': f"{top_kw[0]} ({len(nodes)})"
            })
            
        return {
            'num_clusters': len(clusters),
            'clusters': cluster_info
        }

    def plot_cooccurrence_network(self, output_path: str = None, figsize=(14, 10),
                                   min_frequency: int = 5, max_nodes: int = 50):
        G = self.build_cooccurrence_network(min_frequency)
        
        if len(G.nodes()) == 0:
            print("未找到关键词共现网络（可能需要降低min_frequency）")
            return
        
        if len(G.nodes()) > max_nodes:
            # Filter by degree centraliry or just degree
            degree_dict = dict(G.degree())
            top_nodes = sorted(degree_dict.items(), key=lambda x: x[1], reverse=True)[:max_nodes]
            G = G.subgraph([node for node, _ in top_nodes]).copy() # Use copy to avoid freezing issue if any
        
        # --- Louvain Clustering ---
        clusters = self.perform_clustering(G)
        partition = {}
        if clusters:
            print(f"  识别出 {len(clusters)} 个聚类主题 (Louvain Algorithm)")
            for cid, nodes in clusters.items():
                for node in nodes:
                    partition[node] = cid
        
        # 使用 Visualizer 绘图
        self.visualizer.plot_network(
            G,
            output_path=output_path,
            title=f'关键词共现网络与聚类 (Louvain Clustering, Min Freq >= {min_frequency})',
            figsize=figsize,
            partition=partition,
            node_size_scale=100.0,
            node_size_base=300.0,
            min_label_degree_quantile=0.0 # Label all nodes as per original logic (filtered graph is small enough)
        )
    
    def plot_burst_keywords(self, output_path: str = None, figsize=(14, 8)):
        burst_df = self.detect_burst_keywords()
        
        if len(burst_df) == 0:
            print("未检测到突现关键词")
            return
        
        top_burst = burst_df.head(15)
        
        plt.figure(figsize=figsize)
        
        y_positions = range(len(top_burst))
        
        for idx, row in enumerate(top_burst.itertuples()):
            start_year = row.burst_year_start
            end_year = row.burst_year_end
            score = row.burst_score
            
            plt.barh(y_positions[idx], end_year - start_year + 1, 
                    left=start_year, height=0.6,
                    color=plt.cm.RdYlGn(score / top_burst['burst_score'].max()),
                    edgecolor='navy', alpha=0.7)
            
            plt.text((start_year + end_year) / 2, y_positions[idx], 
                    f"{row.keyword}", 
                    ha='center', va='center', fontsize=9, fontweight='bold',
                    color='white' if score > top_burst['burst_score'].max() * 0.5 else 'black')
        
        plt.xlabel('年份', fontsize=12)
        plt.ylabel('关键词', fontsize=12)
        plt.title('突现关键词时间线', fontsize=14, fontweight='bold')
        plt.yticks(y_positions, [''] * len(top_burst))
        plt.grid(axis='x', alpha=0.3)
        
        # 设置x轴刻度为整数
        min_year = int(top_burst['burst_year_start'].min())
        max_year = int(top_burst['burst_year_end'].max())
        plt.xticks(range(min_year, max_year + 1), range(min_year, max_year + 1))
        
        sm = plt.cm.ScalarMappable(cmap='RdYlGn', 
                                  norm=plt.Normalize(vmin=0, vmax=top_burst['burst_score'].max()))
        sm.set_array([])
        cbar = plt.colorbar(sm, ax=plt.gca())
        cbar.set_label('突现强度', rotation=270, labelpad=15)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def _generate_narrative(self, top_n: int):
        """生成适合直接写入论文Results部分的文字描述"""
        print("\n" + "-"*30)
        print("【论文写作助手 - 自动生成的描述草稿】")
        print("-"*30)

        # 1. 高频词描述
        top_kws = self.keyword_stats.head(5)
        kw_names = top_kws['keyword'].tolist()
        kw_freqs = top_kws['frequency'].tolist()

        if len(kw_names) >= 3:
            text_freq = (
                f"关键词频率分析显示，本研究领域的核心热点集中在 **{kw_names[0]}** (n={kw_freqs[0]})、"
                f"**{kw_names[1]}** (n={kw_freqs[1]}) 和 **{kw_names[2]}** (n={kw_freqs[2]})。"
                f"这表明 {kw_names[0]} 是当前该领域最受关注的研究主题。"
            )
        elif len(kw_names) > 0:
            text_freq = f"关键词频率分析显示，本研究领域的核心热点是 **{kw_names[0]}** (n={kw_freqs[0]})。"
        else:
            text_freq = "关键词数据不足，无法生成描述。"
        print(f"\n[关于研究热点]:\n{text_freq}")
        
        # 2. 共现网络描述
        if self.cooccurrence_matrix:
            G = self.cooccurrence_matrix
            density = nx.density(G)
            nodes = len(G.nodes())
            edges = len(G.edges())
            
            density_desc = "紧密" if density > 0.1 else "相对松散"
            
            text_net = (
                f"关键词共现网络包含 {nodes} 个节点和 {edges} 条连线，网络密度为 {density:.4f}，"
                f"表明该领域的研究主题结构{density_desc}。"
            )
            print(f"\n[关于网络结构]:\n{text_net}")
            
        # 3. 突现词描述
        burst_df = self.detect_burst_keywords()
        if len(burst_df) > 0:
            top_burst = burst_df.iloc[0]
            latest_bursts = burst_df[burst_df['burst_year_end'] >= 2023]
            
            text_burst = (
                f"突现词分析（Burst Detection）揭示了研究热点的演变。**{top_burst['keyword']}** "
                f"表现出最强的突现强度（Score={top_burst['burst_score']:.2f}），"
                f"其爆发期为 {top_burst['burst_year_start']} 年至 {top_burst['burst_year_end']} 年。"
            )
            
            if not latest_bursts.empty:
                recent_kws = ", ".join(latest_bursts['keyword'].head(3).tolist())
                text_burst += f"\n值得注意的是，近年来（2023年至今）持续爆发的关键词包括 **{recent_kws}**，预示着这些可能是未来的研究前沿趋势。"
            
            print(f"\n[关于演变趋势]:\n{text_burst}")
        
        print("-"*60)

    def print_report(self, top_n: int = 30):
        print("="*60)
        print("关键词分析报告")
        print("="*60)
        
        freq_df = self.analyze_keyword_frequency(top_n)
        print(f"\nTop {top_n} 高频关键词:")
        print(freq_df.to_string(index=False))
        
        G = self.build_cooccurrence_network(min_frequency=2)
        print(f"\n关键词共现网络统计:")
        print(f"  关键词总数: {len(G.nodes())}")
        print(f"  共现关系数: {len(G.edges())}")
        print(f"  网络密度: {nx.density(G):.4f}")
        
        if len(G.nodes()) > 0:
            centrality = nx.degree_centrality(G)
            top_central = sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:5]
            print(f"\nTop 5 中心性关键词:")
            for kw, centr in top_central:
                print(f"  {kw}: {centr:.4f}")
        
        burst_df = self.detect_burst_keywords()
        if len(burst_df) > 0:
            print(f"\nTop 10 突现关键词:")
            print(burst_df.head(10)[['keyword', 'burst_year_start', 'burst_year_end', 'burst_score']].to_string(index=False))
            
        # 调用写作助手
        self._generate_narrative(top_n)


if __name__ == "__main__":
    from data_loader import BibDataLoader
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    analyzer = KeywordAnalyzer(df)
    analyzer.print_report()
    analyzer.plot_top_keywords("refs/plots/top_keywords.png", top_n=20)
    analyzer.plot_keyword_wordcloud("refs/plots/keyword_wordcloud.png")
    analyzer.plot_cooccurrence_network("refs/plots/keyword_cooccurrence.png", min_frequency=5)
    analyzer.plot_burst_keywords("refs/plots/burst_keywords.png")
