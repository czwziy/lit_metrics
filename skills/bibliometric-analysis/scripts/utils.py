"""
文献计量学分析工具函数模块

提供通用的工具函数和性能优化方法。
"""

import os
import math
from typing import List, Dict, Tuple, Optional, Any, Iterator
from collections import Counter
from itertools import combinations
import networkx as nx


def build_network_edges(items_list: List[List[str]], 
                        min_weight: int = 1) -> Dict[Tuple[str, str], int]:
    """
    高效构建网络边权重字典
    
    使用 itertools.combinations 优化性能，避免双重循环。
    
    Args:
        items_list: 每个元素是一个列表（如作者列表、关键词列表）
        min_weight: 最小权重阈值
    
    Returns:
        边权重字典，键为 (node1, node2) 元组，值为权重
    
    Example:
        >>> authors = [['A', 'B'], ['B', 'C'], ['A', 'B', 'C']]
        >>> edges = build_network_edges(authors, min_weight=1)
        >>> print(edges)
        {('A', 'B'): 2, ('B', 'C'): 2, ('A', 'C'): 1}
    """
    edge_weights: Dict[Tuple[str, str], int] = Counter()
    
    for items in items_list:
        # 去重并排序，确保 (A,B) 和 (B,A) 被视为同一条边
        unique_items = sorted(set(items))
        
        # 使用 combinations 生成所有可能的边组合
        for item1, item2 in combinations(unique_items, 2):
            edge = (item1, item2)
            edge_weights[edge] += 1
    
    # 过滤低权重边
    if min_weight > 1:
        edge_weights = {k: v for k, v in edge_weights.items() if v >= min_weight}
    
    return dict(edge_weights)


def build_networkx_graph(edge_weights: Dict[Tuple[str, str], int],
                         min_weight: int = 1) -> nx.Graph:
    """
    从边权重字典构建 NetworkX 图
    
    Args:
        edge_weights: 边权重字典
        min_weight: 最小权重阈值
    
    Returns:
        NetworkX 无向图
    """
    G = nx.Graph()
    
    for (node1, node2), weight in edge_weights.items():
        if weight >= min_weight:
            G.add_edge(node1, node2, weight=weight)
    
    return G


def filter_graph_by_degree(G: nx.Graph, max_nodes: int = 50) -> nx.Graph:
    """
    按度数过滤图节点
    
    Args:
        G: 输入图
        max_nodes: 最大保留节点数
    
    Returns:
        过滤后的子图
    """
    if len(G.nodes()) <= max_nodes:
        return G
    
    degree_dict = dict(G.degree())
    top_nodes = sorted(degree_dict.items(), key=lambda x: x[1], reverse=True)[:max_nodes]
    return G.subgraph([node for node, _ in top_nodes]).copy()


def calculate_node_positions(G: nx.Graph, 
                             k: float = 0.5, 
                             iterations: int = 50,
                             seed: int = 42,
                             scale: float = 1.0,
                             center: Optional[Tuple[float, float]] = None,
                             component_spacing: float = 2.0,
                             min_node_distance: float = 0.0) -> Dict:
    """
    计算网络图节点布局 (支持多连通分量优化)
    
    对于非连通图，分别计算每个连通分量的布局，然后将它们紧凑排列。
    解决"子网内部太挤"和"子网之间太疏"的矛盾。
    
    Args:
        G: 输入图
        k: 节点间最优距离参数 (用于局部布局)
        iterations: 布局迭代次数
        seed: 随机种子
        scale: 布局缩放因子 (默认1.0)
        center: 布局中心点 (默认None)
        component_spacing: 组件间距系数 (默认2.0)
        min_node_distance: 节点最小距离 (默认0.0, 设为>0时启用节点分离)
    
    Returns:
        节点位置字典
    """
    # 1. 检查是否为连通图
    if len(G.nodes()) == 0:
        return {}
        
    components = list(nx.connected_components(G))
    num_components = len(components)
    
    # 如果只有一个连通分量，或者节点极少，直接使用全局布局
    if num_components <= 1 or len(G.nodes()) < 10:
        pos = nx.spring_layout(
            G, 
            k=k, 
            iterations=iterations, 
            seed=seed,
            scale=scale,
            center=center
        )
        # 应用节点分离
        if min_node_distance > 0:
            pos = _separate_overlapping_nodes(pos, min_node_distance)
        return pos
    
    # 2. 多连通分量布局策略
    # 按大小排序分量 (大的先排)
    components.sort(key=len, reverse=True)
    
    full_pos = {}
    
    # 估算所需的网格大小
    grid_cols = math.ceil(math.sqrt(num_components))
    grid_rows = math.ceil(num_components / grid_cols)
    
    # 组件之间的间距 (估算值，假设每个组件在 radius=1 的圆内)
    # 稍微留一点 buffer
    spacing_x = component_spacing * scale 
    spacing_y = component_spacing * scale
    
    for idx, nodes in enumerate(components):
        # 提取子图
        sub_G = G.subgraph(nodes)
        
        # 计算子图布局
        # 关键: scale与k成正比，否则spring_layout会把所有布局归一化到[-1,1]导致k无效
        local_k = k
        local_scale = scale * k  # k越大，单个组件占用的空间越大
        
        sub_pos = nx.spring_layout(
            sub_G,
            k=local_k,
            iterations=iterations,
            seed=seed,
            scale=local_scale,  # 使用与k成正比的scale
            center=(0, 0) # 先在原点布局
        )
        
        # 对每个子图应用节点分离
        if min_node_distance > 0:
            sub_pos = _separate_overlapping_nodes(sub_pos, min_node_distance)
        
        # 计算偏移量 (Grid Layout)
        row = idx // grid_cols
        col = idx % grid_cols
        
        offset_x = col * spacing_x
        offset_y = -row * spacing_y # y轴向下排
        
        # 应用偏移
        for node, (x, y) in sub_pos.items():
            full_pos[node] = (x + offset_x, y + offset_y)
            
    # 3. 重新归一化到中心 (可选)
    # 计算整体包围盒
    all_x = [p[0] for p in full_pos.values()]
    all_y = [p[1] for p in full_pos.values()]
    
    if all_x and all_y:
        min_x, max_x = min(all_x), max(all_x)
        min_y, max_y = min(all_y), max(all_y)
        
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        
        # 移回指定中心 (默认 (0,0))
        target_cx, target_cy = center if center else (0, 0)
        shift_x = target_cx - center_x
        shift_y = target_cy - center_y
        
        for node in full_pos:
            x, y = full_pos[node]
            full_pos[node] = (x + shift_x, y + shift_y)

    return full_pos


def _separate_overlapping_nodes(pos: Dict, min_distance: float, max_iterations: int = 50) -> Dict:
    """
    分离重叠的节点，确保任意两节点之间的距离不小于 min_distance
    
    使用迭代推开算法：检测距离过近的节点对，沿连线方向互相推开。
    
    Args:
        pos: 节点位置字典 {node: (x, y)}
        min_distance: 最小允许距离
        max_iterations: 最大迭代次数
    
    Returns:
        调整后的节点位置字典
    """
    if len(pos) < 2:
        return pos
    
    nodes = list(pos.keys())
    new_pos = {n: list(pos[n]) for n in nodes}  # 转为可变列表
    
    for _ in range(max_iterations):
        moved = False
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                n1, n2 = nodes[i], nodes[j]
                x1, y1 = new_pos[n1]
                x2, y2 = new_pos[n2]
                
                dx = x2 - x1
                dy = y2 - y1
                dist = math.sqrt(dx * dx + dy * dy)
                
                if dist < min_distance and dist > 0:
                    # 计算需要推开的距离
                    overlap = (min_distance - dist) / 2 + 0.001
                    
                    # 沿连线方向推开
                    ratio = overlap / dist
                    push_x = dx * ratio
                    push_y = dy * ratio
                    
                    new_pos[n1] = [x1 - push_x, y1 - push_y]
                    new_pos[n2] = [x2 + push_x, y2 + push_y]
                    moved = True
                elif dist == 0:
                    # 完全重叠，随机推开
                    import random
                    angle = random.random() * 2 * math.pi
                    push = min_distance / 2
                    new_pos[n1] = [x1 - push * math.cos(angle), y1 - push * math.sin(angle)]
                    new_pos[n2] = [x2 + push * math.cos(angle), y2 + push * math.sin(angle)]
                    moved = True
        
        if not moved:
            break  # 没有重叠了，提前退出
    
    # 转回元组
    return {n: tuple(p) for n, p in new_pos.items()}


def normalize_text(text: str, lowercase: bool = True, 
                   remove_punctuation: bool = False) -> str:
    """
    标准化文本
    
    Args:
        text: 输入文本
        lowercase: 是否转为小写
        remove_punctuation: 是否移除标点
    
    Returns:
        标准化后的文本
    """
    if not text:
        return ""
    
    result = text.strip()
    
    if lowercase:
        result = result.lower()
    
    if remove_punctuation:
        import re
        result = re.sub(r'[^\w\s]', '', result)
    
    return result


def batch_process(items: List[Any], 
                  batch_size: int = 100) -> Iterator[List[Any]]:
    """
    批量处理列表
    
    Args:
        items: 待处理列表
        batch_size: 批次大小
    
    Yields:
        批次列表
    
    Example:
        >>> for batch in batch_process(range(25), batch_size=10):
        ...     print(len(batch))
        10
        10
        5
    """
    for i in range(0, len(items), batch_size):
        yield items[i:i + batch_size]


def ensure_directory(path: str) -> str:
    """
    确保目录存在，如果不存在则创建
    
    Args:
        path: 目录路径
    
    Returns:
        目录路径
    """
    if path and not os.path.exists(path):
        os.makedirs(path, exist_ok=True)
    return path


def truncate_string(text: str, max_length: int = 50, 
                    suffix: str = "...") -> str:
    """
    截断字符串
    
    Args:
        text: 输入文本
        max_length: 最大长度
        suffix: 截断后缀
    
    Returns:
        截断后的文本
    """
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def format_number(num: float, decimal_places: int = 2) -> str:
    """
    格式化数字显示
    
    Args:
        num: 数字
        decimal_places: 小数位数
    
    Returns:
        格式化后的字符串
    """
    if num is None:
        return "N/A"
    
    if isinstance(num, int) or num == int(num):
        return str(int(num))
    
    return f"{num:.{decimal_places}f}"


def merge_counters(counters: List[Counter]) -> Counter:
    """
    合并多个 Counter 对象
    
    Args:
        counters: Counter 列表
    
    Returns:
        合并后的 Counter
    """
    result = Counter()
    for counter in counters:
        result.update(counter)
    return result


def calculate_percentages(values: List[int], 
                         total: Optional[int] = None) -> List[float]:
    """
    计算百分比
    
    Args:
        values: 数值列表
        total: 总和（若为 None 则自动计算）
    
    Returns:
        百分比列表
    """
    if total is None:
        total = sum(values)
    
    if total == 0:
        return [0.0] * len(values)
    
    return [v / total * 100 for v in values]


def chunk_list(lst: List[Any], n: int) -> Iterator[List[Any]]:
    """
    将列表分割为 n 个大致相等的块
    
    Args:
        lst: 输入列表
        n: 块数
    
    Yields:
        子列表
    """
    chunk_size = len(lst) // n
    remainder = len(lst) % n
    
    start = 0
    for i in range(n):
        end = start + chunk_size + (1 if i < remainder else 0)
        yield lst[start:end]
        start = end


def safe_divide(numerator: float, denominator: float, 
                default: float = 0.0) -> float:
    """
    安全除法，避免除以零错误
    
    Args:
        numerator: 分子
        denominator: 分母
        default: 除零时的默认值
    
    Returns:
        除法结果或默认值
    """
    if denominator == 0:
        return default
    return numerator / denominator


def save_figure_with_vector_format(fig, base_path: str, 
                                   formats: List[str] = None,
                                   dpi: int = 300) -> List[str]:
    """
    保存图表为多种格式（支持矢量图输出）
    
    Args:
        fig: matplotlib Figure对象
        base_path: 基础文件路径（不含扩展名）
        formats: 输出格式列表（如 ['png', 'svg', 'pdf']）
        dpi: 图像分辨率
    
    Returns:
        保存的文件路径列表
    
    Example:
        >>> fig, ax = plt.subplots()
        >>> ax.plot([1, 2, 3])
        >>> paths = save_figure_with_vector_format(fig, 'output/plot', ['png', 'svg'])
        >>> print(paths)
        ['output/plot.png', 'output/plot.svg']
    """
    import os
    from config import get_config
    
    if formats is None:
        config = get_config()
        formats = config.get_output_formats()
    
    saved_paths = []
    
    for fmt in formats:
        if fmt.lower() in ['svg', 'pdf', 'eps']:
            # 矢量图格式
            output_path = f"{base_path}.{fmt.lower()}"
            fig.savefig(output_path, format=fmt.lower(), 
                       bbox_inches='tight', dpi=dpi)
            saved_paths.append(output_path)
        else:
            # 位图格式
            output_path = f"{base_path}.{fmt.lower()}"
            fig.savefig(output_path, format=fmt.lower(),
                       bbox_inches='tight', dpi=dpi)
            saved_paths.append(output_path)
    
    return saved_paths


def get_vector_output_path(png_path: str, vector_format: str = 'svg') -> str:
    """
    根据PNG路径获取矢量图输出路径
    
    Args:
        png_path: PNG文件路径
        vector_format: 矢量图格式
    
    Returns:
        矢量图文件路径
    """
    base_path = os.path.splitext(png_path)[0]
    return f"{base_path}.{vector_format.lower()}"
