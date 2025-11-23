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
from pathlib import Path
from typing import Dict, List, Optional, Any
from crewai import Agent, Task, Crew, LLM
from crewai.tools import BaseTool
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure Gemini LLM
gemini_api_key = os.getenv("GEMINI_API_KEY")
if not gemini_api_key:
    print("Warning: GEMINI_API_KEY not found in environment variables")
    print("Please set GEMINI_API_KEY in your .env file")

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
    """Retrieves the exact source code of a particular function."""
    if not _codebase_path:
        return {"status": "error", "error_message": "Codebase path not set"}
    
    # Get metadata first to find line numbers
    metadata_result = get_function_metadata(func_id)
    if metadata_result["status"] != "success":
        return metadata_result
    
    metadata = metadata_result["metadata"]
    file_path = metadata["file"]
    start_line = metadata["line"]
    end_line = metadata.get("end_line", start_line)
    
    # Resolve file path
    full_file_path = None
    if os.path.isabs(file_path):
        full_file_path = file_path
    else:
        # Try relative to codebase path
        full_file_path = os.path.join(_codebase_path, file_path)
        if not os.path.exists(full_file_path):
            # Try with different path separators
            normalized = file_path.replace("\\", "/")
            full_file_path = os.path.join(_codebase_path, normalized)
    
    if not os.path.exists(full_file_path):
        return {"status": "error", "error_message": f"File not found: {file_path}"}
    
    try:
        with open(full_file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Extract function source (line numbers are 1-indexed)
        source_lines = lines[start_line - 1:end_line]
        source_code = ''.join(source_lines)
        
        return {
            "status": "success",
            "source": source_code,
            "file": file_path,
            "line": start_line,
            "end_line": end_line
        }
    except Exception as e:
        return {"status": "error", "error_message": f"Error reading file: {str(e)}"}


def get_call_sites(func_id: str) -> dict:
    """Returns all the places where a function is called."""
    if not _ast_data:
        return {"status": "error", "error_message": "AST data not loaded"}
    
    # Parse function ID
    if "::" not in func_id:
        return {"status": "error", "error_message": f"Invalid function ID format: {func_id}"}
    
    file_path, func_name = func_id.split("::", 1)
    call_sites = []
    
    # Search through all files
    for key, file_data in _ast_data.items():
        # Search in standalone functions
        for func in file_data.get("functions", []):
            for call in func.get("calls", []):
                called_func = call.get("function", "")
                # Check if this call matches our function
                if called_func == func_name or called_func.endswith(f".{func_name}") or func_name in called_func:
                    call_sites.append({
                        "caller": f"{key}::{func.get('name')}",
                        "file": key,
                        "line": call.get("line"),
                        "call": called_func
                    })
        
        # Search in class methods
        for cls in file_data.get("classes", []):
            for method in cls.get("methods", []):
                for call in method.get("calls", []):
                    called_func = call.get("function", "")
                    if called_func == func_name or called_func.endswith(f".{func_name}") or func_name in called_func:
                        call_sites.append({
                            "caller": f"{key}::{cls.get('name')}.{method.get('name')}",
                            "file": key,
                            "line": call.get("line"),
                            "call": called_func
                        })
    
    return {
        "status": "success",
        "call_sites": call_sites,
        "count": len(call_sites)
    }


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


class GetCallSitesTool(BaseTool):
    name: str = "Get Function Call Sites"
    description: str = "Returns all the places where a function is called. Input should be function ID in format 'file_path::function_name' or 'file_path::Class.method'"
    
    def _run(self, func_id: str) -> str:
        result = get_call_sites(func_id)
        return json.dumps(result, indent=2)


class GetSimilarityScoresTool(BaseTool):
    name: str = "Get Similarity Scores"
    description: str = "Gets similarity scores for a function (used for displaying output). Input should be function ID in format 'file_path::function_name' or 'file_path::Class.method'"
    
    def _run(self, func_id: str) -> str:
        result = get_similarity_scores(func_id)
        return json.dumps(result, indent=2)


def analyze_cluster(cluster_data: Dict, threshold: float) -> str:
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
Average similarity: {cluster_data.get('avg_similarity', 0.0):.3f}
Min similarity: {cluster_data.get('min_similarity', 0.0):.3f}
Max similarity: {cluster_data.get('max_similarity', 0.0):.3f}

Functions in cluster:
{functions_list}

Use the provided tools to:
1. Get metadata for each function using get_function_metadata
2. Get source code for each function using get_function_source
3. Get call sites for each function using get_call_sites
4. Analyze similarity scores using get_similarity_scores

Then provide a comprehensive analysis in this EXACT format:

=== CLUSTER {cluster_data['cluster_id']} RESULT =========================================

Functions:
{functions_list}

Cluster Type: [Category/type of these functions]

Redundant? [YES/NO]

Similarity Summary:
  - Avg similarity: {cluster_data.get('avg_similarity', 0.0):.3f}
  - Min similarity: {cluster_data.get('min_similarity', 0.0):.3f}
  - Max similarity: {cluster_data.get('max_similarity', 0.0):.3f}
  - Redundancy confidence: [LOW/MEDIUM/HIGH]

Behavior Comparison:
  - Shared behavior:
      [List common behaviors]
  - Differences:
      [List key differences]

Unified Function (proposed):
  [Show proposed unified function signature and brief description]

Refactor Plan:
  [Numbered steps for refactoring]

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
        GetCallSitesTool(),
        GetSimilarityScoresTool()
    ]
    
    # Create CrewAI Agent with Gemini LLM
    agent = Agent(
        role='Senior Code Analyst',
        goal='Analyze code clusters and provide detailed refactoring recommendations',
        backstory="""You are an expert code analyst with years of experience in 
        identifying code duplication, redundancy, and refactoring opportunities. 
        You excel at analyzing similar functions and proposing unified solutions.""",
        verbose=True,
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
        verbose=True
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
    
    args = parser.parse_args()
    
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
    
    # Analyze each cluster
    results = []
    for i, cluster in enumerate(clusters, 1):
        print(f"\n{'='*60}")
        print(f"Analyzing Cluster {i}/{len(clusters)}...")
        print(f"{'='*60}")
        
        analysis = analyze_cluster(cluster, threshold)
        results.append({
            "cluster_id": cluster["cluster_id"],
            "analysis": analysis
        })
        
        # Print analysis
        print(f"\n=== CLUSTER {cluster['cluster_id']} RESULT =========================================")
        print(analysis)
        print("="*60)
    
    # Save results if output file specified
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"\n✓ Analysis results saved to {args.output}")
    
    print("\n✓ All clusters analyzed!")


if __name__ == "__main__":
    main()
