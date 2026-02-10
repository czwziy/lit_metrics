"""
Visualization Module for Bibliometric Analysis

Centralizes network and other visualization logic to reduce code redundancy.
"""

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any, Union
import seaborn as sns

from config import get_config
from utils import calculate_node_positions

class NetworkVisualizer:
    """
    Handles network visualization for various bibliometric analyses.
    """
    
    def __init__(self, config=None):
        self.config = config or get_config()
        
    def plot_network(self, 
                     G: nx.Graph,
                     output_path: Optional[str] = None,
                     title: str = "Network Visualization",
                     figsize: Tuple[int, int] = (14, 10),
                     layout_params: Optional[Dict] = None,
                     partition: Optional[Dict[Any, int]] = None,
                     node_size_scale: float = 100.0,
                     node_size_base: float = 300.0,
                     edge_width_scale: float = 3.0,
                     min_label_degree_quantile: float = 0.0, # 0.0 = label all, 0.8 = top 20%
                     font_size: int = 9,
                     alpha_nodes: float = 0.9,
                     alpha_edges: float = 0.3,
                     labels: Optional[Dict[Any, str]] = None):
        """
        Generic function to plot a network graph.
        
        Args:
            G: NetworkX graph
            output_path: Path to save the plot
            title: Plot title
            figsize: Figure size
            layout_params: Override dict for calculate_node_positions (k, iterations, etc.)
            partition: Dictionary mapping nodes to cluster IDs for coloring
            node_size_scale: Multiplier for node degree to determine size
            node_size_base: Base size for nodes
            edge_width_scale: Max width for edges
            min_label_degree_quantile: Quantile threshold for labeling nodes (0-1)
            font_size: Font size for labels
            alpha_nodes: Transparency for nodes
            alpha_edges: Transparency for edges
        """
        if G is None or len(G.nodes()) == 0:
            print(f"Warning: Empty graph provided for {title}")
            return

        plt.figure(figsize=figsize)
        
        # 1. Calculate Layout
        # Default layout params from config
        lp = {
            'k': self.config.network.layout_k,
            'iterations': 100,
            'seed': self.config.network.layout_seed,
            'scale': 1,
            'component_spacing': self.config.network.component_spacing,
            'min_node_distance': self.config.network.min_node_distance
        }
        if layout_params:
            lp.update(layout_params)
            
        pos = calculate_node_positions(G, **lp)
        
        # 2. Node Sizes
        degrees = dict(G.degree())
        # Use weight if available for weighted degree, else just degree
        weighted_degrees = dict(G.degree(weight='weight')) if nx.is_weighted(G) else degrees
        
        # Determine sizes: base + scale * degree
        # Normalize degree for sizing if ranges are large? 
        # For now keep simple formula compatible with previous scripts
        node_sizes = [degrees[n] * node_size_scale + node_size_base for n in G.nodes()]

        # 3. Edges
        edge_weights = [G[u][v].get('weight', 1) for u, v in G.edges()]
        max_weight = max(edge_weights) if edge_weights else 1
        edge_widths = [w / max_weight * edge_width_scale for w in edge_weights]
        
        nx.draw_networkx_edges(G, pos, width=edge_widths, 
                               alpha=alpha_edges, edge_color='#BDC3C7')

        # 4. Nodes (Clustered or Single Color)
        if partition:
            # Draw by cluster
            clusters = {}
            for node, cid in partition.items():
                if cid not in clusters: clusters[cid] = []
                clusters[cid].append(node)
            
            # Sort clusters by size for consistent coloring
            sorted_clusters = sorted(clusters.items(), key=lambda x: len(x[1]), reverse=True)
            
            cmap = plt.cm.tab10
            for cid, nodes in sorted_clusters:
                # Find representative (max degree) for label if needed
                color = cmap(cid % 10)
                
                ns = [degrees[n] * node_size_scale + node_size_base for n in nodes]
                nx.draw_networkx_nodes(G, pos, nodelist=nodes,
                                       node_size=ns,
                                       node_color=[color] * len(nodes),
                                       label=f"Cluster {cid+1}" if len(nodes) > 1 else None,
                                       alpha=alpha_nodes,
                                       edgecolors='white')
        else:
            # Single color or degree-based
            nx.draw_networkx_nodes(G, pos, node_size=node_sizes,
                                   node_color='lightblue',
                                   alpha=alpha_nodes,
                                   edgecolors='white')
                                   
        # 5. Labels
        # Use provided labels or generate default
        if labels is None:
            if min_label_degree_quantile > 0:
                threshold = np.quantile(list(degrees.values()), min_label_degree_quantile)
                labels = {n: n for n in G.nodes() if degrees[n] >= threshold}
            else:
                labels = {n: n for n in G.nodes()}
            
            # Truncate long labels
            labels = {n: (n[:15] + '...') if len(str(n)) > 15 else str(n) for n, l in labels.items()}
        
        nx.draw_networkx_labels(G, pos, labels=labels, 
                                font_size=font_size, 
                                font_weight='bold',
                                font_family='sans-serif')

        # 6. Final Polish
        plt.title(title, fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.axis('off')
        
        # Legend
        if partition:
            plt.legend(loc='upper right', fontsize='small', markerscale=0.7)
            
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi, 
                        bbox_inches=self.config.visualization.bbox_inches)
            print(f"Chart saved: {output_path}")
            
        plt.close()

    def plot_heatmap(self, 
                     matrix: pd.DataFrame, 
                     output_path: Optional[str] = None,
                     title: str = "Heatmap",
                     figsize: Tuple[int, int] = (12, 10),
                     cmap: str = 'YlOrRd'):
        """
        Generic function to plot a heatmap.
        """
        if matrix.empty:
            print(f"Warning: Empty matrix provided for {title}")
            return
            
        plt.figure(figsize=figsize)
        
        # Check if symmetric to mask upper triangle (common in similarity matrices)
        is_symmetric = matrix.equals(matrix.T) if matrix.shape[0] == matrix.shape[1] else False
        
        mask = None
        if is_symmetric:
             mask = np.triu(np.ones_like(matrix, dtype=bool), k=1)
             
        sns.heatmap(matrix, cmap=cmap, square=True, mask=mask,
                    linewidths=0.5, cbar_kws={'shrink': 0.8})
                    
        plt.title(title, fontsize=self.config.visualization.title_fontsize, fontweight='bold')
        plt.xticks(rotation=45, ha='right', fontsize=8)
        plt.yticks(rotation=0, fontsize=8)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=self.config.visualization.figure_dpi, 
                        bbox_inches=self.config.visualization.bbox_inches)
            print(f"Chart saved: {output_path}")
            
        plt.close()
