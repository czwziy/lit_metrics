"""
突现检测模块

实现 Kleinberg 突现检测算法，用于识别研究主题的爆发趋势。
这是文献计量学中识别研究前沿的标准方法。
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional
from collections import defaultdict
from dataclasses import dataclass
from scipy.special import logsumexp

from config import get_config
from exceptions import DataValidationError, validate_dataframe


@dataclass
class BurstInterval:
    """突现区间数据类"""
    start_year: int
    end_year: int
    strength: float
    keyword: str


class KleinbergBurstDetector:
    """
    Kleinberg 突现检测算法实现
    
    基于 Jon Kleinberg (2002) 的 burst detection 算法，
    使用隐马尔可夫模型识别时间序列中的突发模式。
    
    Reference:
        Kleinberg, J. (2002). Bursty and hierarchical structure in streams.
        Data Mining and Knowledge Discovery, 7(4), 373-397.
    """
    
    def __init__(self, s: float = 2.0, gamma: float = 1.0, n_states: int = 3):
        """
        初始化突现检测器
        
        Args:
            s: 状态转换成本参数（越大越难转换到高突现状态）
            gamma: 突现强度参数
            n_states: HMM状态数量（默认3：低、中、高突现）
        """
        self.s = s
        self.gamma = gamma
        self.n_states = n_states
        self.config = get_config()
    
    def _compute_burst_probabilities(self, counts: np.ndarray) -> np.ndarray:
        """
        使用Kleinberg算法计算每个时间点的突现状态概率
        
        Args:
            counts: 时间序列计数
            
        Returns:
            每个时间点的状态概率矩阵 (T x n_states)
        """
        T = len(counts)
        
        # 计算全局平均率
        total_count = np.sum(counts)
        if total_count == 0:
            return np.zeros((T, self.n_states))
        
        global_rate = total_count / T
        
        # 定义各状态的率参数（指数增长）
        # 状态0: 基准率, 状态1: s倍, 状态2: s^2倍, ...
        rates = np.array([global_rate * (self.s ** i) for i in range(self.n_states)])
        
        # 前向-后向算法计算状态概率
        # 对数概率避免下溢
        log_alpha = np.full((T, self.n_states), -np.inf)
        log_beta = np.full((T, self.n_states), -np.inf)
        
        # 初始化
        log_alpha[0, :] = self._compute_emission_logprob(counts[0], rates)
        log_beta[-1, :] = 0.0
        
        # 前向传递
        for t in range(1, T):
            for j in range(self.n_states):
                # 转移概率：允许保持在同一状态或跳转到更高状态
                trans_probs = np.array([
                    -self.gamma * abs(j - k) for k in range(self.n_states)
                ])
                log_alpha[t, j] = self._compute_emission_logprob(counts[t], rates[j]) + \
                                 logsumexp(log_alpha[t-1, :] + trans_probs)
        
        # 后向传递
        for t in range(T-2, -1, -1):
            for i in range(self.n_states):
                trans_probs = np.array([
                    -self.gamma * abs(k - i) for k in range(self.n_states)
                ])
                emission_probs = np.array([
                    self._compute_emission_logprob(counts[t+1], rates[k]) 
                    for k in range(self.n_states)
                ])
                log_beta[t, i] = logsumexp(trans_probs + emission_probs + log_beta[t+1, :])
        
        # 计算状态后验概率
        log_gamma = log_alpha + log_beta
        log_gamma -= logsumexp(log_gamma, axis=1, keepdims=True)
        
        return np.exp(log_gamma)
    
    def _compute_emission_logprob(self, count: int, rate: float) -> float:
        """
        计算泊松分布的发射概率（对数）
        
        Args:
            count: 观测计数
            rate: 泊松率参数
            
        Returns:
            对数概率
        """
        if rate <= 0:
            return -np.inf if count > 0 else 0.0
        # 泊松分布对数概率: log(P(X=k)) = k*log(lambda) - lambda - log(k!)
        return count * np.log(rate) - rate - np.log(np.math.factorial(min(count, 170)))
    
    def _viterbi_decode(self, counts: np.ndarray) -> np.ndarray:
        """
        使用Viterbi算法解码最优状态序列
        
        Args:
            counts: 时间序列计数
            
        Returns:
            最优状态序列
        """
        T = len(counts)
        
        total_count = np.sum(counts)
        if total_count == 0:
            return np.zeros(T, dtype=int)
        
        global_rate = total_count / T
        rates = np.array([global_rate * (self.s ** i) for i in range(self.n_states)])
        
        # 动态规划
        log_delta = np.full((T, self.n_states), -np.inf, dtype=np.float64)
        psi = np.zeros((T, self.n_states), dtype=int)
        
        # 初始化
        log_delta[0, :] = self._compute_emission_logprob(counts[0], rates)
        
        # 递推
        for t in range(1, T):
            for j in range(self.n_states):
                trans_probs = np.array([
                    -self.gamma * abs(j - k) for k in range(self.n_states)
                ])
                scores = log_delta[t-1, :] + trans_probs
                psi[t, j] = np.argmax(scores)
                log_delta[t, j] = scores[psi[t, j]] + \
                                 self._compute_emission_logprob(counts[t], rates[j])
        
        # 回溯
        states = np.zeros(T, dtype=int)
        states[-1] = np.argmax(log_delta[-1, :])
        
        for t in range(T-2, -1, -1):
            states[t] = psi[t+1, states[t+1]]
        
        return states
    
    def detect_bursts(self, df: pd.DataFrame, 
                      keyword_column: str = 'keywords_list',
                      year_column: str = 'year',
                      min_burst_length: int = 2,
                      min_burst_level: int = 1) -> pd.DataFrame:
        """
        检测关键词突现
        
        Args:
            df: 文献数据DataFrame
            keyword_column: 关键词列表列名
            year_column: 年份列名
            min_burst_length: 最小突现持续时间
            min_burst_level: 最小突现级别（0=基准，1=一级突现，2=二级突现...）
        
        Returns:
            突现关键词DataFrame
        """
        validate_dataframe(df, required_columns=[keyword_column, year_column])
        
        # 构建关键词-年份计数矩阵
        keyword_year_counts = self._build_keyword_year_matrix(
            df, keyword_column, year_column
        )
        
        bursts = []
        for keyword, year_counts in keyword_year_counts.items():
            burst_intervals = self._detect_keyword_bursts_hmm(
                keyword, year_counts, min_burst_length, min_burst_level
            )
            bursts.extend(burst_intervals)
        
        if not bursts:
            return pd.DataFrame(columns=['keyword', 'burst_start', 'burst_end', 
                                        'burst_strength', 'burst_duration', 'burst_level'])
        
        # 构建结果DataFrame
        burst_df = pd.DataFrame([
            {
                'keyword': b.keyword,
                'burst_start': b.start_year,
                'burst_end': b.end_year,
                'burst_strength': round(b.strength, 4),
                'burst_duration': b.end_year - b.start_year + 1,
                'burst_level': getattr(b, 'level', 1)
            }
            for b in bursts
        ])
        
        # 按突现强度排序
        burst_df = burst_df.sort_values('burst_strength', ascending=False)
        
        return burst_df.reset_index(drop=True)
    
    def _build_keyword_year_matrix(self, df: pd.DataFrame,
                                    keyword_column: str,
                                    year_column: str) -> Dict[str, Dict[int, int]]:
        """
        构建关键词-年份计数矩阵
        
        Args:
            df: 文献数据
            keyword_column: 关键词列名
            year_column: 年份列名
        
        Returns:
            关键词到年份计数的字典
        """
        keyword_year_counts = defaultdict(lambda: defaultdict(int))
        
        for _, row in df.iterrows():
            year = row[year_column]
            keywords = row[keyword_column]
            
            # 安全检查年份: 使用 try/except 处理各种情况
            try:
                # 检查是否为空/NaN (兼容标量和数组)
                if year is None:
                    continue
                # 处理 numpy 数组或 pandas Series
                if hasattr(year, '__len__') and not isinstance(year, (str, bytes)):
                    # 如果是数组/Series，取第一个值或跳过
                    if len(year) == 0:
                        continue
                    year = year.item() if hasattr(year, 'item') else year[0]
                # 使用 numpy 的 isnan 对标量进行检查
                import numpy as np
                if isinstance(year, (float, np.floating)) and np.isnan(year):
                    continue
                year = int(year)
                if year == 0:
                    continue
            except (ValueError, TypeError):
                continue
            
            # 处理关键词列表
            if isinstance(keywords, list):
                for keyword in keywords:
                    keyword_year_counts[keyword][year] += 1
            elif isinstance(keywords, str):
                keyword_year_counts[keywords][year] += 1
        
        return dict(keyword_year_counts)
    
    def _detect_keyword_bursts_hmm(self, keyword: str,
                                    year_counts: Dict[int, int],
                                    min_burst_length: int,
                                    min_burst_level: int) -> List[BurstInterval]:
        """
        使用HMM检测单个关键词的突现区间
        
        Args:
            keyword: 关键词
            year_counts: 年份-计数字典
            min_burst_length: 最小突现持续时间
            min_burst_level: 最小突现级别
        
        Returns:
            突现区间列表
        """
        if not year_counts:
            return []
        
        # 排序年份
        years = sorted(year_counts.keys())
        min_year, max_year = years[0], years[-1]
        
        # 构建完整的时间序列
        full_years = list(range(min_year, max_year + 1))
        counts = np.array([year_counts.get(y, 0) for y in full_years])
        
        if len(full_years) < min_burst_length:
            return []
        
        # 使用Viterbi算法解码最优状态序列
        states = self._viterbi_decode(counts)
        
        # 提取突现区间（状态 >= min_burst_level）
        bursts = []
        in_burst = False
        burst_start = 0
        burst_level = 0
        
        for i in range(len(full_years)):
            current_level = int(states[i])
            
            if current_level >= min_burst_level and not in_burst:
                # 开始新突现
                in_burst = True
                burst_start = i
                burst_level = current_level
            elif (current_level < min_burst_level or i == len(full_years) - 1) and in_burst:
                # 结束当前突现
                burst_end = i - 1 if current_level < min_burst_level else i
                
                if burst_end - burst_start + 1 >= min_burst_length:
                    # 计算突现强度
                    burst_counts = counts[burst_start:burst_end+1]
                    non_burst_counts = np.concatenate([
                        counts[:burst_start], 
                        counts[burst_end+1:]
                    ]) if burst_end + 1 < len(counts) else counts[:burst_start]
                    
                    non_burst_mean = np.mean(non_burst_counts) if len(non_burst_counts) > 0 else 1e-10
                    burst_mean = np.mean(burst_counts)
                    
                    strength = burst_mean / non_burst_mean if non_burst_mean > 0 else 0
                    
                    interval = BurstInterval(
                        start_year=full_years[burst_start],
                        end_year=full_years[burst_end],
                        strength=strength,
                        keyword=keyword
                    )
                    interval.level = burst_level
                    bursts.append(interval)
                
                in_burst = False
                burst_level = 0
            elif in_burst and current_level > burst_level:
                # 更新最高突现级别
                burst_level = current_level
        
        return bursts
    
    def plot_burst_timeline(self, burst_df: pd.DataFrame,
                            output_path: Optional[str] = None,
                            figsize: Tuple[int, int] = (14, 10),
                            top_n: int = 20) -> None:
        """
        绘制突现时间线图
        
        Args:
            burst_df: 突现检测结果DataFrame
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示前N个突现关键词
        """
        if burst_df.empty:
            print("没有检测到突现关键词")
            return
        
        # 选择前N个
        plot_df = burst_df.head(top_n).copy()
        
        plt.figure(figsize=figsize)
        
        # 反转顺序以便最高强度在顶部
        plot_df = plot_df.iloc[::-1]
        
        y_positions = range(len(plot_df))
        
        # 颜色映射：根据突现强度
        max_strength = plot_df['burst_strength'].max()
        min_strength = plot_df['burst_strength'].min()
        
        for idx, row in enumerate(plot_df.itertuples()):
            start_year = row.burst_start
            end_year = row.burst_end
            strength = row.burst_strength
            
            # 计算颜色（红色系，强度越高越红）
            color_intensity = (strength - min_strength) / (max_strength - min_strength) if max_strength > min_strength else 0.5
            color = plt.cm.Reds(0.3 + 0.7 * color_intensity)
            
            # 绘制突现条
            plt.barh(idx, end_year - start_year + 1, 
                    left=start_year, height=0.6,
                    color=color, edgecolor='darkred', alpha=0.8)
            
            # 添加关键词标签
            plt.text((start_year + end_year) / 2, idx, 
                    f"{row.keyword}", 
                    ha='center', va='center', 
                    fontsize=9, fontweight='bold',
                    color='white' if color_intensity > 0.5 else 'black')
        
        plt.xlabel('年份', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('关键词', fontsize=self.config.visualization.label_fontsize)
        plt.title(f'突现关键词时间线 (Top {top_n})', 
                 fontsize=self.config.visualization.title_fontsize, 
                 fontweight='bold')
        plt.yticks(y_positions, [''] * len(plot_df))
        plt.grid(axis='x', alpha=0.3)
        
        # 设置x轴刻度为整数
        min_year = int(plot_df['burst_start'].min())
        max_year = int(plot_df['burst_end'].max())
        plt.xticks(range(min_year, max_year + 1), range(min_year, max_year + 1))
        
        # 添加颜色条
        sm = plt.cm.ScalarMappable(
            cmap='Reds',
            norm=plt.Normalize(vmin=min_strength, vmax=max_strength)
        )
        sm.set_array([])
        cbar = plt.colorbar(sm, ax=plt.gca())
        cbar.set_label('突现强度', rotation=270, labelpad=20, fontsize=11)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, 
                       dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()
    
    def plot_burst_heatmap(self, df: pd.DataFrame,
                           output_path: Optional[str] = None,
                           figsize: Tuple[int, int] = (14, 10),
                           top_n: int = 30) -> None:
        """
        绘制突现热力图
        
        Args:
            df: 文献数据
            output_path: 输出文件路径
            figsize: 图像尺寸
            top_n: 显示前N个关键词
        """
        # 构建关键词-年份矩阵
        keyword_year_counts = self._build_keyword_year_matrix(
            df, 'keywords_list', 'year'
        )
        
        if not keyword_year_counts:
            print("没有关键词数据")
            return
        
        # 计算每个关键词的总频次
        keyword_totals = {
            kw: sum(counts.values()) 
            for kw, counts in keyword_year_counts.items()
        }
        
        # 选择高频关键词
        top_keywords = sorted(keyword_totals.items(), 
                             key=lambda x: x[1], 
                             reverse=True)[:top_n]
        top_keyword_names = [kw for kw, _ in top_keywords]
        
        # 确定年份范围
        all_years = set()
        for counts in keyword_year_counts.values():
            all_years.update(counts.keys())
        
        if not all_years:
            return
        
        years = sorted([int(y) for y in all_years])
        
        # 构建矩阵
        matrix = []
        for keyword in top_keyword_names:
            row = [keyword_year_counts[keyword].get(year, 0) for year in years]
            matrix.append(row)
        
        matrix = np.array(matrix)
        
        # 归一化每行
        row_sums = matrix.sum(axis=1, keepdims=True)
        matrix_norm = np.divide(matrix, row_sums, 
                               where=row_sums!=0, 
                               out=np.zeros_like(matrix, dtype=float))
        
        plt.figure(figsize=figsize)
        
        im = plt.imshow(matrix_norm, cmap='YlOrRd', aspect='auto')
        
        plt.xticks(range(len(years)), years, rotation=45)
        plt.yticks(range(len(top_keyword_names)), 
                  [kw[:30] for kw in top_keyword_names])
        
        plt.xlabel('年份', fontsize=self.config.visualization.label_fontsize)
        plt.ylabel('关键词', fontsize=self.config.visualization.label_fontsize)
        plt.title('关键词年度分布热力图', 
                 fontsize=self.config.visualization.title_fontsize, 
                 fontweight='bold')
        
        plt.colorbar(im, label='相对频率')
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, 
                       dpi=self.config.visualization.figure_dpi,
                       bbox_inches=self.config.visualization.bbox_inches)
            print(f"图表已保存: {output_path}")
        plt.close()


def detect_burst_keywords(df: pd.DataFrame, 
                          min_burst_length: int = 2,
                          s: float = 2.0) -> pd.DataFrame:
    """
    便捷的突现关键词检测函数
    
    Args:
        df: 文献数据
        min_burst_length: 最小突现持续时间
        s: 突现检测敏感度参数
    
    Returns:
        突现关键词DataFrame
    """
    detector = KleinbergBurstDetector(s=s)
    return detector.detect_bursts(df, min_burst_length=min_burst_length)


if __name__ == "__main__":
    from data_loader import BibDataLoader
    from config import configure_analysis
    
    # 初始化配置
    configure_analysis()
    
    loader = BibDataLoader("refs/scored_included.bib")
    df = loader.to_dataframe()
    
    # 突现检测
    detector = KleinbergBurstDetector(s=2.0)
    burst_df = detector.detect_bursts(df, min_burst_length=2)
    
    print("="*60)
    print("突现关键词检测结果")
    print("="*60)
    print(burst_df.head(20).to_string(index=False))
    
    # 可视化
    detector.plot_burst_timeline(burst_df, "refs/plots/burst_timeline.png")
    detector.plot_burst_heatmap(df, "refs/plots/burst_heatmap.png")
