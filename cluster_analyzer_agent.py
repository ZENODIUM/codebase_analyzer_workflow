#!/usr/bin/env python3
"""
Cluster Analyzer AI Agent

Uses CrewAI Agent with Gemini to analyze code clusters and suggest refactoring.
"""

import json
import os
import sys
import ast
import argparse
import difflib
import re
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from crewai import Agent, Task, Crew, LLM
from crewai.tools import BaseTool
from dotenv import load_dotenv

# Global flag for showing warnings
_show_warnings = False

# Suppress all warnings by default
warnings.filterwarnings('ignore')

# Load environment variables
load_dotenv()

# Configure Gemini LLM
gemini_api_key = os.getenv("GEMINI_API_KEY")

gemini_llm = LLM(
     model='gemini/gemini-2.5-pro',  # Can change to 'gemini/gemini-3-pro-preview' if needed
    api_key=gemini_api_key,
    temperature=0.0  # Lower temperature for more consistent results
)


# Global data stores
_ast_data = {}
_similarity_results = {}
_codebase_path = None


def load_ast_data(json_path: str) -> Dict:
    """Load AST data from codebase_ast.json."""
    global _ast_data
    with open(json_path, 'r', encoding='utf-8') as f:
        _ast_data = json.load(f)
    return _ast_data


def load_similarity_results(json_path: str) -> Dict:
    """Load similarity results."""
    global _similarity_results
    with open(json_path, 'r', encoding='utf-8') as f:
        _similarity_results = json.load(f)
    return _similarity_results


def get_function_metadata(func_id: str) -> dict:
    """Retrieves AST-level metadata for a single function just for basic infromation about the function contents"""
    if not _ast_data:
        return {"status": "error", "error_message": "AST data not loaded"}
    
    # Parse function ID
    if "::" not in func_id:
        return {"status": "error", "error_message": f"Invalid function ID format: {func_id}"}
    
    file_path, func_name = func_id.split("::", 1)
    
    # Find the file in AST data
    file_data = None
    for key, data in _ast_data.items():
        if key == file_path or key.endswith(file_path) or file_path in key:
            file_data = data
            break
    
    if not file_data:
        return {"status": "error", "error_message": f"File not found: {file_path}"}
    
    # Check if it's a method (has dot) or standalone function
    if "." in func_name:
        # It's a method: Class.method
        class_name, method_name = func_name.split(".", 1)
        
        # Search in classes
        for cls in file_data.get("classes", []):
            if cls.get("name") == class_name:
                for method in cls.get("methods", []):
                    if method.get("name") == method_name:
                        return {
                            "status": "success",
                            "metadata": {
                                "name": method_name,
                                "full_name": func_name,
                                "class": class_name,
                                "file": file_path,
                                "line": method.get("line"),
                                "end_line": method.get("end_line"),
                                "args": method.get("arguments", []),
                                "returns": method.get("returns"),
                                "docstring": method.get("docstring"),
                                "variables": method.get("variables", []),
                                "calls": method.get("calls", []),
                                "attributes": method.get("attributes", []),
                                "decorators": method.get("decorators", []),
                                "is_async": method.get("is_async", False)
                            }
                        }
    else:
        # It's a standalone function
        for func in file_data.get("functions", []):
            if func.get("name") == func_name:
                return {
                    "status": "success",
                    "metadata": {
                        "name": func_name,
                        "full_name": func_name,
                        "file": file_path,
                        "line": func.get("line"),
                        "end_line": func.get("end_line"),
                        "args": func.get("arguments", []),
                        "returns": func.get("returns"),
                        "docstring": func.get("docstring"),
                        "variables": func.get("variables", []),
                        "calls": func.get("calls", []),
                        "attributes": func.get("attributes", []),
                        "decorators": func.get("decorators", []),
                        "is_async": func.get("is_async", False)
                    }
                }
    
    return {"status": "error", "error_message": f"Function not found: {func_name}"}


def get_function_source(func_id: str) -> dict:
    """Retrieves the exact source code of a particular function using AST."""
    if not _codebase_path:
        return {"status": "error", "error_message": "Codebase path not set"}
    
    if not _ast_data:
        return {"status": "error", "error_message": "AST data not loaded"}
    
    # Parse function ID
    if "::" not in func_id:
        return {"status": "error", "error_message": f"Invalid function ID format: {func_id}"}
    
    file_path_key, func_name = func_id.split("::", 1)
    
    # Find the file in AST data - try multiple matching strategies
    file_data = None
    actual_file_path = None
    
    for key, data in _ast_data.items():
        # Try exact match
        if key == file_path_key:
            file_data = data
            actual_file_path = key
            break
        # Try with normalized separators
        normalized_key = key.replace("\\", "/")
        normalized_func = file_path_key.replace("\\", "/")
        if normalized_key == normalized_func or key.endswith(file_path_key) or file_path_key in key:
            file_data = data
            actual_file_path = key
            break
    
    if not file_data:
        return {"status": "error", "error_message": f"File not found in AST data: {file_path_key}"}
    
    # Get function metadata to find line numbers
    metadata_result = get_function_metadata(func_id)
    if metadata_result["status"] != "success":
        return metadata_result
    
    metadata = metadata_result["metadata"]
    start_line = metadata["line"]
    end_line = metadata.get("end_line", start_line)
    
    # Resolve actual file path
    full_file_path = None
    if os.path.isabs(actual_file_path):
        full_file_path = actual_file_path
    else:
        # Try relative to codebase path
        full_file_path = os.path.join(_codebase_path, actual_file_path)
        if not os.path.exists(full_file_path):
            # Try with different path separators
            normalized = actual_file_path.replace("\\", "/")
            full_file_path = os.path.join(_codebase_path, normalized)
        if not os.path.exists(full_file_path):
            # Try just the filename
            filename = os.path.basename(actual_file_path)
            for root, dirs, files in os.walk(_codebase_path):
                if filename in files:
                    full_file_path = os.path.join(root, filename)
                    break
    
    if not full_file_path or not os.path.exists(full_file_path):
        return {"status": "error", "error_message": f"File not found: {actual_file_path}. Tried: {full_file_path}"}
    
    try:
        # Read file and parse with AST to get exact function
        with open(full_file_path, 'r', encoding='utf-8') as f:
            source_code = f.read()
        
        # Parse with AST to extract exact function
        tree = ast.parse(source_code, filename=full_file_path)
        
        # Find the function node
        func_node = None
        if "." in func_name:
            # It's a method: Class.method
            class_name, method_name = func_name.split(".", 1)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef) and node.name == class_name:
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == method_name:
                            func_node = item
                            break
                    if func_node:
                        break
        else:
            # It's a standalone function
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == func_name:
                    func_node = node
                    break
        
        if func_node:
            # Extract exact function source using line numbers from AST
            lines = source_code.splitlines(keepends=True)
            # AST line numbers are 1-indexed
            start = func_node.lineno - 1
            # Get end line - use end_lineno if available, otherwise estimate
            if hasattr(func_node, 'end_lineno') and func_node.end_lineno:
                end = func_node.end_lineno
            else:
                # Estimate end by finding last line of function body
                end = start
                if func_node.body:
                    for stmt in ast.walk(func_node):
                        if hasattr(stmt, 'lineno') and stmt.lineno:
                            end = max(end, stmt.lineno)
            
            # Extract function source
            if end > len(lines):
                end = len(lines)
            function_source = ''.join(lines[start:end])
            
            return {
                "status": "success",
                "source": function_source,
                "file": actual_file_path,
                "line": func_node.lineno,
                "end_line": end
            }
        else:
            # Fallback to line-based extraction
            lines = source_code.splitlines(keepends=True)
            if start_line <= len(lines):
                end = min(end_line, len(lines))
                function_source = ''.join(lines[start_line - 1:end])
                return {
                    "status": "success",
                    "source": function_source,
                    "file": actual_file_path,
                    "line": start_line,
                    "end_line": end
                }
            else:
                return {"status": "error", "error_message": f"Function not found in AST: {func_name}"}
                
    except SyntaxError as e:
        return {"status": "error", "error_message": f"Syntax error in file: {str(e)}"}
    except Exception as e:
        return {"status": "error", "error_message": f"Error reading file: {str(e)}"}


def get_similarity_scores(func_id: str) -> dict:
    """Gets similarity scores for a function (used for displaying output)."""
    if not _similarity_results:
        return {"status": "error", "error_message": "Similarity results not loaded"}
    
    if func_id in _similarity_results:
        return {
            "status": "success",
            "similar_functions": _similarity_results[func_id]
        }
    else:
        # Try with normalized path separators
        normalized_id = func_id.replace("/", "\\")
        if normalized_id in _similarity_results:
            return {
                "status": "success",
                "similar_functions": _similarity_results[normalized_id]
            }
        else:
            return {
                "status": "error",
                "error_message": f"Function not found in similarity results: {func_id}"
            }


# CrewAI Tools
class GetFunctionMetadataTool(BaseTool):
    name: str = "Get Function Metadata"
    description: str = "Retrieves AST-level metadata for a single function to get basic information about the function contents. Input should be function ID in format 'file_path::function_name' or 'file_path::Class.method'"
    
    def _run(self, func_id: str) -> str:
        result = get_function_metadata(func_id)
        return json.dumps(result, indent=2)


class GetFunctionSourceTool(BaseTool):
    name: str = "Get Function Source Code"
    description: str = "Retrieves the exact source code of a particular function. Input should be function ID in format 'file_path::function_name' or 'file_path::Class.method'"
    
    def _run(self, func_id: str) -> str:
        result = get_function_source(func_id)
        return json.dumps(result, indent=2)


class GetSimilarityScoresTool(BaseTool):
    name: str = "Get Similarity Scores"
    description: str = "Gets similarity scores for a function (used for displaying output). Input should be function ID in format 'file_path::function_name' or 'file_path::Class.method'"
    
    def _run(self, func_id: str) -> str:
        result = get_similarity_scores(func_id)
        return json.dumps(result, indent=2)


def colorize_diff(diff_text: str) -> str:
    """Colorize diff output: green for additions (+), red for deletions (-)."""
    # ANSI color codes from printte.py
    RED_BG = "\033[38;5;15;48;5;124m"  # White text on muted red background
    GREEN_BG = "\033[38;5;15;48;5;22m"  # White text on dark green background
    RESET = "\033[0m"
    
    lines = diff_text.splitlines(keepends=True)
    colorized_lines = []
    
    for line in lines:
        if line.startswith('+') and not line.startswith('+++'):
            # Addition line - green
            colorized_lines.append(f"{GREEN_BG}{line}{RESET}")
        elif line.startswith('-') and not line.startswith('---'):
            # Deletion line - red
            colorized_lines.append(f"{RED_BG}{line}{RESET}")
        else:
            # Context or header line - no color
            colorized_lines.append(line)
    
    return ''.join(colorized_lines)


def analyze_cluster(cluster_data: Dict, threshold: float, verbose: bool = True) -> str:
    """Analyze a single cluster using the AI agent."""
    functions = cluster_data["functions"]
    similarity_scores = cluster_data.get("similarity_scores", {})
    
    # Build context for the agent
    functions_list = "\n".join([f"  - {func_id}" for func_id in functions])
    
    task_description = f"""
Analyze the following cluster of similar functions:

Cluster ID: {cluster_data['cluster_id']}
Number of functions: {cluster_data['size']}
Threshold: {threshold}

Functions in cluster:
{functions_list}

Note: Use the get_similarity_scores tool for each function to get actual similarity data and analyze the relationships between functions in this cluster.

Use the provided tools to:
1. Get metadata for each function using get_function_metadata
2. Get source code for each function using get_function_source
3. Analyze similarity scores using get_similarity_scores

Then provide a comprehensive analysis in this EXACT format:

=== CLUSTER {cluster_data['cluster_id']} RESULT =========================================

Functions:
{functions_list}

Cluster Type: [Category/type of these functions]

Similarity Analysis:
  [Analyze the similarity scores between functions in this cluster. Use get_similarity_scores tool to get actual similarity data for each function. Provide meaningful analysis of how similar these functions are, including specific similarity scores between pairs if relevant.]

Behavior Comparison:
  - Shared behavior:
      [List common behaviors]
  - Differences:
      [List key differences]

Unified Function (proposed):
  [Show proposed unified function signature and brief description]

Refactor Plan:
  [Numbered steps for refactoring]

Code Changes:
  For each function that needs to be changed, provide:
  
  Function: [function_id]
  File: [file_path]
  
  Original Code:
  ```python
  [original function code here]
  ```
  
  Modified Code:
  ```python
  [modified function code here]
  ```
  
  [Repeat for each function that needs changes]

Impact:
  - Functions: [count]
  - Files touched: [count]
  - Call sites affected: [count]

Risk Level: [LOW/MEDIUM/HIGH]

Estimated Lines Removed: [number]

Suggested Tests:
  [List of test cases]

==============================================================
"""
    
    # Create CrewAI tools
    tools = [
        GetFunctionMetadataTool(),
        GetFunctionSourceTool(),
        GetSimilarityScoresTool()
    ]
    
    # Create CrewAI Agent with Gemini LLM
    agent = Agent(
        role='Senior Code Analyst',
        goal='Analyze code clusters and provide detailed refactoring recommendations',
        backstory="""You are an expert code analyst with years of experience in 
        identifying code duplication, redundancy, and refactoring opportunities. 
        You excel at analyzing similar functions and proposing unified solutions.""",
        verbose=verbose,
        allow_delegation=False,
        tools=tools,
        llm=gemini_llm
    )
    
    # Create Task
    task = Task(
        description=task_description,
        agent=agent,
        expected_output="A comprehensive cluster analysis in the exact format specified"
    )
    
    # Create Crew
    crew = Crew(
        agents=[agent],
        tasks=[task],
        verbose=verbose
    )
    
    # Execute
    try:
        result = crew.kickoff()
        return str(result)
    except Exception as e:
        return f"Error analyzing cluster: {str(e)}\nTraceback: {type(e).__name__}"


def main():
    parser = argparse.ArgumentParser(
        description="Analyze code clusters using AI Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        'clusters_json',
        type=str,
        help='Path to clusters JSON file'
    )
    
    parser.add_argument(
        '--ast-json',
        type=str,
        required=True,
        help='Path to codebase_ast.json file'
    )
    
    parser.add_argument(
        '--similarity-json',
        type=str,
        required=True,
        help='Path to similarity_results.json file'
    )
    
    parser.add_argument(
        '--codebase-path',
        type=str,
        required=True,
        help='Path to the codebase directory'
    )
    
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.7,
        help='Similarity threshold used (default: 0.7)'
    )
    
    parser.add_argument(
        '--output',
        '-o',
        type=str,
        help='Output file for analysis results (default: stdout)'
    )
    
    parser.add_argument(
        '--show-thinking',
        action='store_true',
        help='Show CrewAI thinking/verbose output (default: False)'
    )
    
    parser.add_argument(
        '--show-diff',
        action='store_true',
        help='Show diff preview of code changes (default: False)'
    )
    
    parser.add_argument(
        '--apply-refactor',
        action='store_true',
        help='Apply refactoring changes to source files (default: False)'
    )
    
    parser.add_argument(
        '--show-warnings',
        action='store_true',
        help='Show warnings (default: False, warnings are suppressed)'
    )
    
    parser.add_argument(
        '--show-agent-output',
        action='store_true',
        help='Show agent analysis output for each cluster (default: False)'
    )
    
    args = parser.parse_args()
    
    # Set global warning flag
    global _show_warnings
    _show_warnings = args.show_warnings
    
    # Configure warnings based on flag
    if _show_warnings:
        warnings.filterwarnings('default')
    else:
        warnings.filterwarnings('ignore')
    
    # Show GEMINI_API_KEY warning if flag is set
    if not gemini_api_key and _show_warnings:
        print("Warning: GEMINI_API_KEY not found in environment variables")
        print("Please set GEMINI_API_KEY in your .env file")
    
    # Determine verbose setting (default: False, only True if --show-thinking is set)
    verbose = args.show_thinking
    
    # Load data
    print("Loading data...")
    load_ast_data(args.ast_json)
    load_similarity_results(args.similarity_json)
    global _codebase_path
    _codebase_path = args.codebase_path
    
    # Load clusters
    print(f"Loading clusters from {args.clusters_json}...")
    with open(args.clusters_json, 'r', encoding='utf-8') as f:
        clusters_data = json.load(f)
    
    threshold = clusters_data.get("threshold", args.threshold)
    clusters = clusters_data.get("clusters", [])
    
    print(f"Found {len(clusters)} clusters to analyze")
    
    # Import refactor utilities
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from refactor_applier import extract_code_changes, generate_diff, apply_code_change, save_code_changes
    
    # Analyze each cluster
    results = []
    all_code_changes = []
    
    for i, cluster in enumerate(clusters, 1):
        print(f"\n{'-'*60}")
        print(f"Analyzing Cluster {i}/{len(clusters)}...")
        print(f"{'-'*60}")
        
        analysis = analyze_cluster(cluster, threshold, verbose)
        
        # Extract code changes from analysis
        changes = extract_code_changes(analysis)
        for change in changes:
            change['cluster_id'] = cluster['cluster_id']
            all_code_changes.append(change)
        
        results.append({
            "cluster_id": cluster["cluster_id"],
            "analysis": analysis,
            "code_changes": changes
        })
        
        # Print analysis only if flag is set
        if args.show_agent_output:
            print(f"\n=== CLUSTER {cluster['cluster_id']} RESULT =========================================")
            print(analysis)
            print("="*60)
    
    # Save results if output file specified
    output_dir = os.path.dirname(args.output) if args.output else '.'
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"\n✓ Analysis results saved to {args.output}")
    
    # Save code changes
    if all_code_changes:
        changes_file = save_code_changes(all_code_changes, output_dir)
        print(f"✓ Code changes saved to {changes_file}")
        
        # Show diffs if requested
        if args.show_diff:
            print("\n" + "-"*60)
            print("CODE CHANGE DIFFS")
            print("-"*60)
            for change in all_code_changes:
                print(f"\n--- Function: {change['function_id']} ---")
                print(f"File: {change['file_path']}")
                diff = generate_diff(
                    change['original_code'],
                    change['modified_code'],
                    change['file_path'],
                    change['function_id']
                )
                colorized_diff = colorize_diff(diff)
                print(colorized_diff)
        
        # Apply changes if requested
        if args.apply_refactor:
            print("\n" + "-"*60)
            print("APPLYING REFACTORING CHANGES")
            print("-"*60)
            applied_count = 0
            failed_count = 0
            for change in all_code_changes:
                print(f"\nApplying changes to {change['function_id']}...")
                success, message = apply_code_change(
                    change['file_path'],
                    change['original_code'],
                    change['modified_code'],
                    args.codebase_path
                )
                if success:
                    print(f"  ✓ {message}")
                    applied_count += 1
                else:
                    print(f"  ✗ {message}")
                    failed_count += 1
            print(f"\n✓ Refactoring complete: {applied_count} applied, {failed_count} failed")
    else:
        print("\nNo code changes found in analysis.")
    
    print("\n✓ All clusters analyzed!")


if __name__ == "__main__":
    main()
