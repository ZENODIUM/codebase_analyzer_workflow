#!/usr/bin/env python3
"""
Similarity Cluster Graph Generator

Creates an undirected graph where nodes are functions and edges represent
similarity relationships above a threshold. Shows connected components (clusters).
"""

import json
import os
import sys
import argparse
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from typing import Dict, List, Set, Tuple
from collections import defaultdict


def load_similarity_results(json_path: str) -> Dict[str, List[Dict]]:
    """Load similarity results from JSON file."""
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: Similarity results file not found: {json_path}")
        sys.exit(1)
    except Exception as e:
        print(f"Error loading similarity results: {e}")
        sys.exit(1)


def build_similarity_graph(similarity_results: Dict[str, List[Dict]], 
                           threshold: float) -> Tuple[nx.Graph, Dict]:
    """
    Build an undirected graph from similarity results.
    
    Args:
        similarity_results: Dictionary mapping function IDs to list of similar functions
        threshold: Minimum similarity score to create an edge
        
    Returns:
        graph: NetworkX undirected graph
        node_info: Dictionary with node metadata
    """
    graph = nx.Graph()
    node_info = {}
    edge_count = 0
    
    # Add all functions as nodes
    for func_id in similarity_results.keys():
        graph.add_node(func_id)
        # Extract function name for display
        func_name = func_id.split('::')[-1] if '::' in func_id else func_id
        file_path = func_id.split('::')[0] if '::' in func_id else ''
        node_info[func_id] = {
            'name': func_name,
            'file': file_path,
            'full_id': func_id
        }
    
    # Add edges for similarity relationships above threshold
    for func_id, similar_funcs in similarity_results.items():
        for similar in similar_funcs:
            similar_id = similar.get('id', '')
            score = similar.get('score', 0.0)
            
            # Only add edge if score >= threshold and both nodes exist
            if score >= threshold and similar_id in graph.nodes():
                # Add edge (undirected, so we only need to add once)
                if not graph.has_edge(func_id, similar_id):
                    graph.add_edge(func_id, similar_id, weight=score)
                    edge_count += 1
    
    print(f"Created similarity graph with {len(graph.nodes())} nodes and {edge_count} edges")
    print(f"Threshold: {threshold}")
    
    return graph, node_info


def get_connected_components(graph: nx.Graph, min_size: int = 2) -> List[List[str]]:
    """Get all connected components (clusters) from the graph.
    
    Args:
        graph: NetworkX graph
        min_size: Minimum cluster size to include (default: 2)
    
    Returns:
        List of clusters with size >= min_size
    """
    components = list(nx.connected_components(graph))
    # Filter to only components with size >= min_size
    filtered_components = [list(comp) for comp in components if len(comp) >= min_size]
    return filtered_components


def save_clusters_to_json(graph: nx.Graph, 
                          similarity_results: Dict[str, List[Dict]],
                          threshold: float,
                          output_file: str,
                          min_cluster_size: int = 2) -> Dict:
    """Save cluster information to JSON file."""
    components = get_connected_components(graph, min_cluster_size)
    
    clusters_data = {
        "threshold": threshold,
        "min_cluster_size": min_cluster_size,
        "total_clusters": len(components),
        "total_functions": len(graph.nodes()),
        "clusters": []
    }
    
    for i, comp in enumerate(components, 1):
        cluster_info = {
            "cluster_id": i,
            "functions": sorted(list(comp)),
            "size": len(comp),
            "similarity_scores": {}
        }
        
        # Calculate similarity metrics for this cluster
        similarities = []
        for func_id in comp:
            if func_id in similarity_results:
                # Get similarities within this cluster
                for similar in similarity_results[func_id]:
                    similar_id = similar.get('id', '')
                    score = similar.get('score', 0.0)
                    if similar_id in comp and score >= threshold:
                        similarities.append(score)
                        if func_id not in cluster_info["similarity_scores"]:
                            cluster_info["similarity_scores"][func_id] = []
                        cluster_info["similarity_scores"][func_id].append({
                            "function": similar_id,
                            "score": score
                        })
        
        if similarities:
            cluster_info["avg_similarity"] = sum(similarities) / len(similarities)
            cluster_info["min_similarity"] = min(similarities)
            cluster_info["max_similarity"] = max(similarities)
        else:
            cluster_info["avg_similarity"] = 0.0
            cluster_info["min_similarity"] = 0.0
            cluster_info["max_similarity"] = 0.0
        
        clusters_data["clusters"].append(cluster_info)
    
    # Save to file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(clusters_data, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Clusters saved to {output_file}")
    return clusters_data


def visualize_similarity_clusters(graph: nx.Graph, 
                                  node_info: Dict,
                                  output_file: str = "similarity_cluster_graph.png",
                                  threshold: float = 0.7,
                                  min_cluster_size: int = 2):
    """
    Visualize the similarity cluster graph with connected components.
    
    Args:
        graph: NetworkX undirected graph
        node_info: Dictionary with node metadata
        output_file: Output image file path
        threshold: Similarity threshold used
        min_cluster_size: Minimum cluster size to display (default: 2)
    """
    if len(graph.nodes()) == 0:
        print("No nodes in graph to visualize!")
        return
    
    # Get connected components (clusters)
    components = get_connected_components(graph, min_cluster_size)
    
    # print(f"\nFound {len(components)} cluster(s) (size >= {min_cluster_size})")
    # for i, comp in enumerate(components, 1):
    #     print(f"  Cluster {i}: {len(comp)} functions")
    #     # Show first few function names
    #     func_names = [node_info[node]['name'] for node in comp[:5]]
    #     print(f"    Functions: {', '.join(func_names)}")
    #     if len(comp) > 5:
    #         print(f"    ... and {len(comp) - 5} more")
    
    # Create figure
    fig, ax = plt.subplots(figsize=(20, 16))
    
    # Use spring layout for better visualization
    pos = nx.spring_layout(graph, k=2, iterations=50, seed=42)
    
    # Color nodes by cluster
    node_colors = []
    try:
        color_map = plt.cm.get_cmap('tab20')  # Use tab20 colormap for clusters
    except AttributeError:
        # For newer matplotlib versions
        import matplotlib.cm as cm
        color_map = cm.get_cmap('tab20')
    
    # Assign colors to components
    component_colors = {}
    component_index_map = {}  # Map component to its index for legend matching
    for i, comp in enumerate(components):
        color = color_map(i % 20)
        for node in comp:
            component_colors[node] = color
        # Store the index for this component (for legend matching)
        component_index_map[tuple(sorted(comp))] = i
    
    # Color isolated nodes (size 1) gray
    isolated_color = '#CCCCCC'
    for node in graph.nodes():
        if node in component_colors:
            node_colors.append(component_colors[node])
        else:
            node_colors.append(isolated_color)
    
    # Draw nodes
    nx.draw_networkx_nodes(graph, pos,
                          node_color=node_colors,
                          node_size=1500,
                          alpha=0.9,
                          ax=ax)
    
    # Draw edges with thickness based on similarity score
    edges = graph.edges(data=True)
    edge_weights = [edge[2].get('weight', 0.5) for edge in edges]
    # Normalize weights for visualization (0.5 to 3.0 width)
    min_weight = min(edge_weights) if edge_weights else threshold
    max_weight = max(edge_weights) if edge_weights else 1.0
    if max_weight > min_weight:
        edge_widths = [0.5 + 2.5 * (w - min_weight) / (max_weight - min_weight) 
                      for w in edge_weights]
    else:
        edge_widths = [1.5] * len(edges)
    
    nx.draw_networkx_edges(graph, pos,
                          width=edge_widths,
                          alpha=0.6,
                          edge_color='gray',
                          ax=ax)
    
    # Draw labels (just function names)
    labels = {node: node_info[node]['name'] for node in graph.nodes()}
    nx.draw_networkx_labels(graph, pos, labels, 
                           font_size=8, 
                           font_weight='bold',
                           ax=ax)
    
    # Create legend - use same color calculation as nodes
    legend_items = []
    for i, comp in enumerate(components[:10]):  # Show first 10 clusters (0-indexed)
        # Use the same index calculation as component_colors
        color = color_map(i % 20)
        func_names = [node_info[node]['name'] for node in comp[:3]]
        label = f"Cluster {i+1} ({len(comp)} functions): {', '.join(func_names)}"
        if len(comp) > 3:
            label += "..."
        legend_items.append(mpatches.Patch(color=color, label=label))
    
    if len(components) > 10:
        legend_items.append(mpatches.Patch(color='#CCCCCC', 
                                          label=f"... and {len(components) - 10} more clusters"))
    
    # Add isolated nodes info
    isolated_count = len([n for n in graph.nodes() if n not in component_colors])
    if isolated_count > 0:
        legend_items.append(mpatches.Patch(color=isolated_color, 
                                          label=f"Isolated nodes: {isolated_count}"))
    
    plt.legend(handles=legend_items, loc='upper left', 
              title=f'Similarity Clusters (threshold: {threshold})',
              fontsize=9)
    
    plt.title(f"Function Similarity Cluster Graph\n"
              f"{len(graph.nodes())} functions, {len(graph.edges())} similarity relationships, "
              f"{len(components)} clusters (size >= {min_cluster_size})",
              fontsize=16, fontweight='bold', pad=20)
    plt.axis('off')
    plt.tight_layout()
    
    # Save figure
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\n✓ Similarity cluster graph saved to {output_file}")
    plt.close()  # Close figure to free memory


def print_cluster_statistics(graph: nx.Graph, node_info: Dict, min_cluster_size: int = 2):
    """Print statistics about the similarity clusters."""
    components = get_connected_components(graph, min_cluster_size)
    
    print("\n" + "-"*60)
    print("Similarity Cluster Statistics:")
    print("-"*60)
    print(f"Total functions: {len(graph.nodes())}")
    print(f"Total similarity relationships: {len(graph.edges())}")
    print(f"Number of clusters (size >= {min_cluster_size}): {len(components)}")
    
    if components:
        # Sort by size
        components_sorted = sorted(components, key=len, reverse=True)
        print(f"\nTop clusters by size:")
        for i, comp in enumerate(components_sorted[:10], 1):
            func_names = [node_info[node]['name'] for node in comp[:5]]
            print(f"  Cluster {i}: {len(comp)} functions")
            print(f"    {', '.join(func_names)}")
            if len(comp) > 5:
                print(f"    ... and {len(comp) - 5} more")
    
    # Isolated nodes
    # isolated = [n for n in graph.nodes() 
    #             if not any(n in comp for comp in components)]
    # if isolated:
    #     print(f"\nIsolated functions (no similar functions above threshold): {len(isolated)}")
    #     isolated_names = [node_info[n]['name'] for n in isolated[:10]]
    #     print(f"  {', '.join(isolated_names)}")
    #     if len(isolated) > 10:
    #         print(f"  ... and {len(isolated) - 10} more")
    
    print("-"*60)


def main():
    parser = argparse.ArgumentParser(
        description="Generate similarity cluster graph from similarity results",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python similarity_cluster_graph.py similarity_results.json
  python similarity_cluster_graph.py similarity_results.json --threshold 0.75
  python similarity_cluster_graph.py similarity_results.json --output clusters.png
        """
    )
    
    parser.add_argument(
        'similarity_json',
        type=str,
        help='Path to similarity_results.json file'
    )
    
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.7,
        help='Similarity score threshold for edges (default: 0.7)'
    )
    
    parser.add_argument(
        '--output',
        '-o',
        default='similarity_cluster_graph.png',
        help='Output image file (default: similarity_cluster_graph.png)'
    )
    
    parser.add_argument(
        '--clusters-json',
        type=str,
        help='Path to save clusters JSON file (optional)'
    )
    
    parser.add_argument(
        '--min-cluster-size',
        type=int,
        default=2,
        help='Minimum cluster size to include (default: 2)'
    )
    
    args = parser.parse_args()
    
    # Load similarity results
    print(f"Loading similarity results from {args.similarity_json}...")
    similarity_results = load_similarity_results(args.similarity_json)
    print(f"Loaded similarity data for {len(similarity_results)} functions")
    
    # Build graph
    print(f"\nBuilding similarity graph (threshold: {args.threshold})...")
    graph, node_info = build_similarity_graph(similarity_results, args.threshold)
    
    # Print statistics
    print_cluster_statistics(graph, node_info, args.min_cluster_size)
    
    # Save clusters to JSON if requested
    if args.clusters_json:
        save_clusters_to_json(graph, similarity_results, args.threshold, args.clusters_json, args.min_cluster_size)
    
    # Visualize
    visualize_similarity_clusters(graph, node_info, args.output, args.threshold, args.min_cluster_size)
    
    print(f"\n✓ Done! Cluster graph saved to {args.output}")


if __name__ == "__main__":
    main()

