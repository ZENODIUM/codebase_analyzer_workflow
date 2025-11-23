#!/usr/bin/env python3
"""
Function Dependency Graph Generator

Takes a codebase folder and generates a visual dependency graph showing
all function calls and relationships between functions.
"""

import ast
import os
import sys
import argparse
import json
import pickle
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from collections import defaultdict
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors


class FunctionCallExtractor(ast.NodeVisitor):
    """AST visitor to extract function definitions and their calls."""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.functions = {}  # {function_name: {'line': int, 'calls': set, 'file': str}}
        self.current_function = None
        self.function_stack = []
        
    def visit_FunctionDef(self, node):
        """Extract function definition."""
        self._process_function(node, is_async=False)
    
    def visit_AsyncFunctionDef(self, node):
        """Extract async function definition."""
        self._process_function(node, is_async=True)
    
    def _process_function(self, node, is_async=False):
        """Process a function definition."""
        func_name = node.name
        full_name = func_name
        
        # If we're inside a class, prefix with class name
        if self.function_stack and self.function_stack[-1].get('type') == 'class':
            class_name = self.function_stack[-1]['name']
            full_name = f"{class_name}.{func_name}"
        
        # Create function ID in the same format as chroma_ast_importer: file_path::function_name
        # Normalize path separators to match similarity_results.json format (use backslashes)
        file_path_normalized = self.file_path.replace('/', '\\')
        func_id = f"{file_path_normalized}::{full_name}"
        
        # Create function entry
        func_info = {
            'name': func_name,
            'full_name': full_name,
            'line': node.lineno,
            'file': self.file_path,
            'calls': set(),
            'is_async': is_async,
            'is_method': self.function_stack and self.function_stack[-1].get('type') == 'class'
        }
        
        # Use func_id as the key to match similarity_results.json format
        self.functions[func_id] = func_info
        old_function = self.current_function
        self.current_function = func_info
        self.function_stack.append({'type': 'function', 'name': full_name})
        
        # Visit function body to find calls
        self.generic_visit(node)
        
        self.function_stack.pop()
        self.current_function = old_function
    
    def visit_ClassDef(self, node):
        """Extract class definition."""
        class_info = {
            'type': 'class',
            'name': node.name,
            'line': node.lineno
        }
        self.function_stack.append(class_info)
        self.generic_visit(node)
        self.function_stack.pop()
    
    def visit_Call(self, node):
        """Extract function calls."""
        if self.current_function:
            call_name = self._get_call_name(node.func)
            if call_name:
                self.current_function['calls'].add(call_name)
        self.generic_visit(node)
    
    def _get_call_name(self, node):
        """Get function name from call node."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            # Handle method calls like obj.method()
            obj_name = self._get_call_name(node.value)
            if obj_name:
                # Return both instance.method and try to infer Class.method
                return f"{obj_name}.{node.attr}"
            return node.attr
        elif isinstance(node, ast.Call):
            # Handle chained calls
            return self._get_call_name(node.func)
        elif isinstance(node, ast.Constant):
            # Handle string constants (rare)
            return None
        return None


def extract_functions_from_file(file_path: str) -> Dict[str, Dict]:
    """Extract functions and their calls from a Python file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        tree = ast.parse(content, filename=file_path)
        extractor = FunctionCallExtractor(file_path)
        extractor.visit(tree)
        
        return extractor.functions
    except SyntaxError as e:
        print(f"Syntax error in {file_path}: {e}", file=sys.stderr)
        return {}
    except Exception as e:
        print(f"Error processing {file_path}: {e}", file=sys.stderr)
        return {}


def find_python_files(directory: str) -> List[str]:
    """Find all Python files in a directory recursively."""
    python_files = []
    directory_path = Path(directory)
    
    if not directory_path.exists():
        print(f"Error: Directory '{directory}' does not exist", file=sys.stderr)
        return []
    
    if not directory_path.is_dir():
        print(f"Error: '{directory}' is not a directory", file=sys.stderr)
        return []
    
    # Common directories to ignore
    ignore_dirs = {'.git', '__pycache__', '.venv', 'venv', 'env', 'node_modules', 
                   '.pytest_cache', '.mypy_cache', '.idea', '.vscode'}
    
    for root, dirs, files in os.walk(directory):
        # Filter out ignored directories
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        
        for file in files:
            if file.endswith('.py'):
                python_files.append(os.path.join(root, file))
    
    return sorted(python_files)


def build_dependency_graph_from_json(json_path: str) -> Tuple[nx.DiGraph, Dict[str, Dict]]:
    """Build dependency graph from existing JSON file (more reliable)."""
    import json
    
    print(f"Loading JSON file: {json_path}")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    graph = nx.DiGraph()
    function_info = {}
    all_functions = {}
    
    # Extract functions from JSON structure
    for file_key, file_data in data.items():
        if not isinstance(file_data, dict):
            continue
        
        file_path = file_data.get("file_path", file_key)
        
        # Process standalone functions
        for func in file_data.get("functions", []):
            func_name = func.get("name", "")
            # Use the same format as chroma_ast_importer: file_path::function_name
            full_name = f"{file_path}::{func_name}"
            all_functions[full_name] = {
                'name': func_name,
                'full_name': full_name,
                'file': file_path,
                'line': func.get("line", 0),
                'calls': set(),
                'is_method': False
            }
            
            # Extract function calls
            for call in func.get("calls", []):
                called_func = call.get("function", "")
                if called_func:
                    all_functions[full_name]['calls'].add(called_func)
        
        # Process class methods
        for cls in file_data.get("classes", []):
            class_name = cls.get("name", "")
            for method in cls.get("methods", []):
                method_name = method.get("name", "")
                # Use the same format: file_path::Class.method
                full_name = f"{file_path}::{class_name}.{method_name}"
                all_functions[full_name] = {
                    'name': method_name,
                    'full_name': full_name,
                    'file': file_path,
                    'line': method.get("line", 0),
                    'calls': set(),
                    'is_method': True,
                    'class': class_name
                }
                
                # Extract method calls
                for call in method.get("calls", []):
                    called_func = call.get("function", "")
                    if called_func:
                        all_functions[full_name]['calls'].add(called_func)
    
    # Add nodes to graph
    for func_name, info in all_functions.items():
        graph.add_node(func_name, **info)
        function_info[func_name] = info
    
    # Add edges with improved matching
    edge_count = 0
    unmatched_calls = []
    
    # Built-in functions and constructors to exclude
    excluded_calls = {
        'print', 'len', 'str', 'int', 'float', 'dict', 'list', 'set', 'tuple', 'bool',
        'jsonify', 'request', 'json', 'os', 'sys', 'open', 'range', 'enumerate',
        'User', 'Product', 'Logger', 'InventoryManager', 'UserRole', 'app',  # Constructors
        'Exception', 'ValueError', 'FileNotFoundError', 'TypeError',  # Exception classes
    }
    
    # Create a lookup for faster matching: function_name -> list of full_ids
    name_to_ids = {}
    for full_id in all_functions.keys():
        if "::" in full_id:
            name_part = full_id.split("::")[-1]
            if name_part not in name_to_ids:
                name_to_ids[name_part] = []
            name_to_ids[name_part].append(full_id)
    
    for func_name, info in all_functions.items():
        for called_func in info['calls']:
            # Skip excluded calls
            if called_func in excluded_calls:
                continue
            
            matched = False
            
            # Direct match (exact) - check if called_func is a full ID
            if called_func in all_functions:
                graph.add_edge(func_name, called_func)
                edge_count += 1
                matched = True
            else:
                # Try various matching strategies
                # 1. instance.method -> Class.method (capitalize first letter)
                # e.g., "logger.log" -> find "file::Logger.log"
                if '.' in called_func:
                    parts = called_func.split('.')
                    if len(parts) == 2:
                        instance_name, method_name = parts
                        class_name = instance_name.capitalize()
                        
                        # Get caller's file to match within same file context
                        caller_file = func_name.split("::")[0] if "::" in func_name else ""
                        
                        # Try exact Class.method match in same file first
                        potential_match = f"{class_name}.{method_name}"
                        if caller_file:
                            exact_match = f"{caller_file}::{potential_match}"
                            if exact_match in all_functions:
                                graph.add_edge(func_name, exact_match)
                                edge_count += 1
                                matched = True
                        
                        # If not found in same file, try any file
                        if not matched:
                            # Try to find any function ending with ::Class.method
                            if potential_match in name_to_ids:
                                # Prefer same file if available
                                if caller_file:
                                    for match_id in name_to_ids[potential_match]:
                                        if match_id.startswith(f"{caller_file}::"):
                                            graph.add_edge(func_name, match_id)
                                            edge_count += 1
                                            matched = True
                                            break
                                
                                # If not found in same file, use first match
                                if not matched and name_to_ids[potential_match]:
                                    graph.add_edge(func_name, name_to_ids[potential_match][0])
                                    edge_count += 1
                                    matched = True
                            
                            # If still not found, try to find any method with that name
                            if not matched:
                                # Look for any function ending with .method_name
                                for full_id in all_functions.keys():
                                    if "::" in full_id:
                                        func_part = full_id.split("::")[-1]
                                        if func_part.endswith(f".{method_name}"):
                                            graph.add_edge(func_name, full_id)
                                            edge_count += 1
                                            matched = True
                                            break
                
                # 2. Try simple name match (for standalone functions)
                # e.g., "format_currency" -> find "file::format_currency"
                if not matched and called_func not in ['print', 'len', 'str', 'int', 'dict', 'list', 'set', 'tuple', 
                                                       'jsonify', 'request', 'json', 'os', 'sys', 'User', 'Product', 
                                                       'Logger', 'InventoryManager', 'UserRole', 'app']:
                    caller_file = func_name.split("::")[0] if "::" in func_name else ""
                    
                    # First try same file
                    if caller_file:
                        same_file_match = f"{caller_file}::{called_func}"
                        if same_file_match in all_functions:
                            graph.add_edge(func_name, same_file_match)
                            edge_count += 1
                            matched = True
                    
                    # If not in same file, try to find any match (be more lenient)
                    if not matched:
                        # Use the name_to_ids lookup for faster matching
                        if called_func in name_to_ids:
                            matches = name_to_ids[called_func]
                            
                            if len(matches) == 1:
                                # Only one match, safe to use
                                graph.add_edge(func_name, matches[0])
                                edge_count += 1
                                matched = True
                            elif len(matches) > 1:
                                # Multiple matches - try to find the most likely one
                                # Prefer matches in the same directory/module
                                if caller_file:
                                    caller_dir = os.path.dirname(caller_file) if os.path.dirname(caller_file) else ""
                                    for match in matches:
                                        match_file = match.split("::")[0] if "::" in match else ""
                                        match_dir = os.path.dirname(match_file) if os.path.dirname(match_file) else ""
                                        if caller_dir and match_dir == caller_dir:
                                            graph.add_edge(func_name, match)
                                            edge_count += 1
                                            matched = True
                                            break
                                
                                # If still not matched, use first match
                                if not matched:
                                    graph.add_edge(func_name, matches[0])
                                    edge_count += 1
                                    matched = True
                        else:
                            # Fallback: try exact match with any file
                            matches = [f for f in all_functions.keys() 
                                     if f.endswith(f"::{called_func}")]
                            if matches:
                                graph.add_edge(func_name, matches[0])
                                edge_count += 1
                                matched = True
            
            if not matched:
                unmatched_calls.append((func_name, called_func))
    
    print(f"Found {len(all_functions)} function(s)")
    print(f"Found {edge_count} internal function call relationship(s)")
    
    # Debug: Show some actual matches
    if edge_count > 0:
        print(f"\nSample relationships found:")
        sample_edges = list(graph.edges())[:10]
        for caller, callee in sample_edges:
            print(f"  {caller.split('::')[-1]} -> {callee.split('::')[-1]}")
        if len(graph.edges()) > 10:
            print(f"  ... and {len(graph.edges()) - 10} more")
    
    if unmatched_calls and len(unmatched_calls) <= 20:
        print(f"\nUnmatched calls (external or not found): {len(unmatched_calls)}")
        for caller, callee in unmatched_calls[:10]:
            print(f"  {caller.split('::')[-1]} -> {callee}")
        if len(unmatched_calls) > 10:
            print(f"  ... and {len(unmatched_calls) - 10} more")
    
    return graph, function_info


def build_dependency_graph(codebase_path: str) -> Tuple[nx.DiGraph, Dict[str, Dict]]:
    """
    Build a dependency graph from a codebase.
    
    Returns:
        graph: NetworkX directed graph
        function_info: Dictionary with function metadata
    """
    print(f"Scanning codebase: {codebase_path}")
    python_files = find_python_files(codebase_path)
    
    if not python_files:
        print("No Python files found!", file=sys.stderr)
        return nx.DiGraph(), {}
    
    print(f"Found {len(python_files)} Python file(s)")
    print("Extracting functions and calls...")
    
    all_functions = {}
    function_info = {}
    
    # Extract functions from all files
    for file_path in python_files:
        functions = extract_functions_from_file(file_path)
        all_functions.update(functions)
        function_info.update(functions)
    
    print(f"Found {len(all_functions)} function(s)")
    
    # Debug: Print some function names and their calls
    if len(all_functions) > 0:
        print("\nSample functions and their calls:")
        sample_count = 0
        for func_name, info in list(all_functions.items())[:5]:
            calls_list = list(info['calls'])[:5]
            print(f"  {func_name}: calls {len(info['calls'])} function(s)")
            if calls_list:
                print(f"    Examples: {', '.join(calls_list)}")
            sample_count += 1
    
    # Build graph
    graph = nx.DiGraph()
    
    # Add all functions as nodes
    for func_name, info in all_functions.items():
        graph.add_node(func_name, **info)
    
    # Add edges for function calls
    edge_count = 0
    unmatched_calls = []
    
    for func_name, info in all_functions.items():
        for called_func in info['calls']:
            matched = False
            
            # Direct match
            if called_func in all_functions:
                graph.add_edge(func_name, called_func)
                edge_count += 1
                matched = True
            else:
                # Try to match instance.method to Class.method
                # e.g., "logger.log" -> "Logger.log"
                # e.g., "user.get_display_name" -> "User.get_display_name"
                if '.' in called_func:
                    parts = called_func.split('.')
                    if len(parts) == 2:
                        instance_name, method_name = parts
                        # Try to find Class.method by capitalizing first letter
                        class_name = instance_name.capitalize()
                        potential_match = f"{class_name}.{method_name}"
                        if potential_match in all_functions:
                            graph.add_edge(func_name, potential_match)
                            edge_count += 1
                            matched = True
                        else:
                            # Try all possible class.method combinations
                            for defined_func in all_functions.keys():
                                if defined_func.endswith(f".{method_name}"):
                                    graph.add_edge(func_name, defined_func)
                                    edge_count += 1
                                    matched = True
                                    break
            
            if not matched:
                unmatched_calls.append((func_name, called_func))
    
    print(f"Found {edge_count} internal function call relationship(s)")
    if unmatched_calls and len(unmatched_calls) <= 20:
        print(f"\nUnmatched calls (external or not found): {len(unmatched_calls)}")
        for caller, callee in unmatched_calls[:10]:
            print(f"  {caller} -> {callee}")
        if len(unmatched_calls) > 10:
            print(f"  ... and {len(unmatched_calls) - 10} more")
    
    return graph, function_info


def load_similarity_results(json_path: str) -> Dict[str, List[Dict]]:
    """Load similarity results from JSON file."""
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Warning: Similarity results file not found: {json_path}")
        return {}
    except Exception as e:
        print(f"Warning: Error loading similarity results: {e}")
        return {}


def normalize_func_id(func_id: str) -> str:
    """Normalize function ID to match similarity_results.json format."""
    # Replace forward slashes with backslashes
    normalized = func_id.replace('/', '\\')
    return normalized


def get_similarity_count(func_id: str, similarity_results: Dict[str, List[Dict]], 
                        threshold: float) -> int:
    """
    Count how many of the top 5 similar functions have scores above threshold.
    
    Returns:
        Count of similar functions above threshold (0-5)
    """
    # Try exact match first
    if func_id in similarity_results:
        similar_funcs = similarity_results[func_id]
    else:
        # Try normalized version (handle path separator differences)
        normalized_id = normalize_func_id(func_id)
        if normalized_id in similarity_results:
            similar_funcs = similarity_results[normalized_id]
        else:
            # Try reverse normalization (backslash to forward slash)
            reverse_normalized = func_id.replace('\\', '/')
            if reverse_normalized in similarity_results:
                similar_funcs = similarity_results[reverse_normalized]
            else:
                return 0
    
    # Get top 5 (they should already be sorted, but take first 5)
    top_5 = similar_funcs[:5]
    
    # Count how many have score >= threshold
    count = sum(1 for item in top_5 if item.get('score', 0) >= threshold)
    return count


def get_color_for_similarity_count(count: int) -> str:
    """Get color based on similarity count (0-5)."""
    color_map = {
        0: '#2ECC71',      # Green
        1: '#F4D03F',      # Dark Yellow
        2: '#F39C12',     # Yellow Orange
        3: '#E67E22',     # Orange
        4: '#E74C3C',     # Orange Red
        5: '#C0392B'      # Red
    }
    return color_map.get(count, '#95A5A6')  # Default gray


def visualize_graph(graph: nx.DiGraph, function_info: Dict[str, Dict], 
                   output_file: str = "function_dependency_graph.png",
                   layout: str = "spring",
                   similarity_json: str = None,
                   similarity_threshold: float = 0.7):
    """
    Visualize the dependency graph.
    
    Args:
        graph: NetworkX graph
        function_info: Function metadata
        output_file: Output image file
        layout: Layout algorithm ('spring', 'hierarchical', 'circular', 'kamada_kawai')
    """
    if len(graph.nodes()) == 0:
        print("No functions found to visualize!")
        return
    
    print(f"\nGenerating visualization with {len(graph.nodes())} nodes and {len(graph.edges())} edges...")
    
    # Load similarity results if provided
    similarity_results = {}
    use_similarity_colors = False
    if similarity_json and os.path.exists(similarity_json):
        similarity_results = load_similarity_results(similarity_json)
        if similarity_results:
            use_similarity_colors = True
            print(f"Loaded similarity results for {len(similarity_results)} functions")
            print(f"Using similarity threshold: {similarity_threshold}")
    
    # Create figure
    plt.figure(figsize=(20, 16))
    
    # Choose layout
    if layout == "spring":
        pos = nx.spring_layout(graph, k=2, iterations=50, seed=42)
    elif layout == "hierarchical":
        try:
            pos = nx.nx_agraph.graphviz_layout(graph, prog='dot')
        except:
            print("Warning: graphviz not available, using spring layout")
            pos = nx.spring_layout(graph, k=2, iterations=50, seed=42)
    elif layout == "circular":
        pos = nx.circular_layout(graph)
    elif layout == "kamada_kawai":
        pos = nx.kamada_kawai_layout(graph)
    else:
        pos = nx.spring_layout(graph, k=2, iterations=50, seed=42)
    
    # Color nodes based on similarity or type
    node_colors = []
    similarity_counts = {}
    matched_count = 0
    unmatched_nodes = []
    
    for node in graph.nodes():
        if use_similarity_colors:
            # Count similar functions above threshold
            count = get_similarity_count(node, similarity_results, similarity_threshold)
            similarity_counts[node] = count
            
            # Debug: track matches
            normalized = normalize_func_id(node)
            if normalized in similarity_results or node in similarity_results:
                matched_count += 1
            else:
                unmatched_nodes.append(node)
            
            color = get_color_for_similarity_count(count)
            node_colors.append(color)
        else:
            # Fallback to type-based coloring
            info = function_info.get(node, {})
            if info.get('is_method', False):
                node_colors.append('#FF6B6B')  # Red for methods
            else:
                node_colors.append('#4ECDC4')  # Teal for functions
    
    # Debug output
    if use_similarity_colors:
        print(f"\nSimilarity coloring:")
        print(f"  Matched nodes: {matched_count}/{len(graph.nodes())}")
        if unmatched_nodes:
            print(f"  Unmatched nodes (will be green): {len(unmatched_nodes)}")
            print(f"    Examples: {unmatched_nodes[:5]}")
        
        # Show some examples of similarity counts with details
        print(f"\nSample similarity counts (threshold: {similarity_threshold}):")
        example_count = 0
        for node, count in similarity_counts.items():
            if count > 0 and example_count < 10:
                # Show which similar functions are above threshold
                normalized = normalize_func_id(node)
                func_id_to_check = normalized if normalized in similarity_results else node
                if func_id_to_check in similarity_results:
                    similar_funcs = similarity_results[func_id_to_check][:5]
                    above_threshold = [f"{item['id'].split('::')[-1]}({item['score']:.3f})" 
                                      for item in similar_funcs if item.get('score', 0) >= similarity_threshold]
                    print(f"  {node.split('::')[-1]}: {count} similar above threshold")
                    print(f"    Above threshold: {', '.join(above_threshold)}")
                    example_count += 1
    
    # Draw nodes
    nx.draw_networkx_nodes(graph, pos, 
                          node_color=node_colors,
                          node_size=1500,
                          alpha=0.9)
    
    # Draw edges
    nx.draw_networkx_edges(graph, pos,
                           edge_color='gray',
                           arrows=True,
                           arrowsize=20,
                           arrowstyle='->',
                           alpha=0.6,
                           width=1.5)
    
    # Draw labels
    labels = {node: node.split('.')[-1] for node in graph.nodes()}  # Show just function name
    nx.draw_networkx_labels(graph, pos, labels, font_size=8, font_weight='bold')
    
    # Create legend
    if use_similarity_colors:
        # Create legend for similarity-based colors
        legend_items = [
            mpatches.Patch(color='#2ECC71', label='0 similar (Green)'),
            mpatches.Patch(color='#F4D03F', label='1 similar (Dark Yellow)'),
            mpatches.Patch(color='#F39C12', label='2 similar (Yellow Orange)'),
            mpatches.Patch(color='#E67E22', label='3 similar (Orange)'),
            mpatches.Patch(color='#E74C3C', label='4 similar (Orange Red)'),
            mpatches.Patch(color='#C0392B', label='5 similar (Red)'),
        ]
        plt.legend(handles=legend_items, loc='upper left', title=f'Similarity (threshold: {similarity_threshold})')
    else:
        # Fallback legend for type-based colors
        function_patch = mpatches.Patch(color='#4ECDC4', label='Functions')
        method_patch = mpatches.Patch(color='#FF6B6B', label='Methods')
        plt.legend(handles=[function_patch, method_patch], loc='upper left')
    
    plt.title(f"Function Dependency Graph\n{len(graph.nodes())} functions, {len(graph.edges())} relationships", 
              fontsize=16, fontweight='bold', pad=20)
    plt.axis('off')
    plt.tight_layout()
    
    # Save figure
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ Graph saved to {output_file}")
    
    # Also try to display if possible
    try:
        plt.show()
    except:
        print("(Graph display not available in this environment)")


def print_graph_stats(graph: nx.DiGraph, function_info: Dict[str, Dict]):
    """Print statistics about the dependency graph."""
    print("\n" + "="*60)
    print("Graph Statistics:")
    print("="*60)
    print(f"Total functions: {len(graph.nodes())}")
    print(f"Total relationships: {len(graph.edges())}")
    
    # Functions with most callers (in-degree)
    in_degrees = dict(graph.in_degree())
    top_called = sorted(in_degrees.items(), key=lambda x: x[1], reverse=True)[:5]
    if top_called:
        print(f"\nMost called functions (in-degree):")
        for func, count in top_called:
            print(f"  {func}: called by {count} function(s)")
    
    # Functions that call the most (out-degree)
    out_degrees = dict(graph.out_degree())
    top_callers = sorted(out_degrees.items(), key=lambda x: x[1], reverse=True)[:5]
    if top_callers:
        print(f"\nFunctions that call the most (out-degree):")
        for func, count in top_callers:
            print(f"  {func}: calls {count} function(s)")
    
    # Functions with no dependencies (leaf nodes)
    leaf_nodes = [node for node in graph.nodes() if graph.out_degree(node) == 0]
    if leaf_nodes:
        print(f"\nLeaf functions (call no other functions): {len(leaf_nodes)}")
        for node in leaf_nodes[:10]:
            print(f"  {node}")
        if len(leaf_nodes) > 10:
            print(f"  ... and {len(leaf_nodes) - 10} more")
    
    print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description="Generate a visual dependency graph of function calls in a codebase",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python function_dependency_graph.py sample_project
  python function_dependency_graph.py ./src --output graph.png
  python function_dependency_graph.py myproject --layout hierarchical
        """
    )
    
    parser.add_argument(
        'codebase_path',
        type=str,
        help='Path to the codebase directory to analyze (or JSON file path)'
    )
    
    parser.add_argument(
        '--json',
        action='store_true',
        help='Use JSON file instead of parsing codebase (codebase_path should be JSON file)'
    )
    
    parser.add_argument(
        '--output',
        '-o',
        default='function_dependency_graph.png',
        help='Output image file (default: function_dependency_graph.png)'
    )
    
    parser.add_argument(
        '--layout',
        choices=['spring', 'hierarchical', 'circular', 'kamada_kawai'],
        default='spring',
        help='Graph layout algorithm (default: spring)'
    )
    
    parser.add_argument(
        '--no-display',
        action='store_true',
        help='Do not display the graph, only save to file'
    )
    
    parser.add_argument(
        '--similarity-json',
        type=str,
        help='Path to similarity_results.json file for similarity-based coloring'
    )
    
    parser.add_argument(
        '--similarity-threshold',
        type=float,
        default=0.7,
        help='Similarity score threshold for coloring (default: 0.7)'
    )
    
    parser.add_argument(
        '--save-graph',
        type=str,
        help='Save graph to file (pickle format) for later use'
    )
    
    args = parser.parse_args()
    
    # Build dependency graph
    if args.json or args.codebase_path.endswith('.json'):
        graph, function_info = build_dependency_graph_from_json(args.codebase_path)
    else:
        graph, function_info = build_dependency_graph(args.codebase_path)
    
    if len(graph.nodes()) == 0:
        print("No functions found. Exiting.")
        sys.exit(1)
    
    # Print statistics
    print_graph_stats(graph, function_info)
    
    # Save graph if requested
    if args.save_graph:
        try:
            with open(args.save_graph, 'wb') as f:
                pickle.dump(graph, f)
            print(f"✓ Graph saved to {args.save_graph} (pickle format)")
        except Exception as e:
            print(f"✗ Error saving graph: {e}")
    
    # Visualize
    visualize_graph(graph, function_info, args.output, args.layout, 
                   args.similarity_json, args.similarity_threshold)
    
    print(f"\n✓ Done! Dependency graph saved to {args.output}")


if __name__ == "__main__":
    main()

