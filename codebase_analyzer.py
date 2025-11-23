#!/usr/bin/env python3
"""
Complete Codebase Analyzer Workflow

This script orchestrates the complete analysis workflow:
1. Extract AST from codebase -> JSON
2. Import to ChromaDB with embeddings
3. Find similarity relationships
4. Generate and visualize dependency graph (function calls)
5. Generate and visualize similarity cluster graph (similarity clusters)
"""

import os
import sys
import argparse
import subprocess
import json
import pyfiglet
from pathlib import Path
from typing import Optional


def run_command(cmd: list, description: str) -> bool:
    """Run a command and return True if successful."""
    #print(f"\n{'='*60}")
    #print(f"Step: {description}")
    #print(f"{'='*60}")
    #print(f"Running: {' '.join(cmd)}")
    print()
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=False)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"✗ Error: {description} failed with exit code {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"✗ Error: Command not found. Make sure Python is in your PATH.")
        return False


def check_dependencies():
    """Check if required Python packages are installed."""
    required_packages = [
        'chromadb', 'google.genai', 'dotenv', 'networkx', 'matplotlib'
    ]
    missing = []
    
    for package in required_packages:
        try:
            if package == 'google.genai':
                __import__('google.genai')
            elif package == 'dotenv':
                __import__('dotenv')
            else:
                __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print("⚠ Missing dependencies:")
        for pkg in missing:
            print(f"  - {pkg}")
        print("\nInstall with: pip install -r requirements.txt")
        return False
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Complete codebase analysis workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
This script runs the complete analysis pipeline:
1. Extract AST from codebase to JSON
2. Import to ChromaDB with embeddings
3. Find similarity relationships
4. Generate dependency graph

Examples:
  python codebase_analyzer.py sample_project
  python codebase_analyzer.py ./src --threshold 0.75
  python codebase_analyzer.py myproject --output-dir ./analysis_results
        """
    )
    
    parser.add_argument(
        'codebase_path',
        type=str,
        help='Path to the codebase directory to analyze'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='./analysis_output',
        help='Output directory for all generated files (default: ./analysis_output)'
    )
    
    parser.add_argument(
        '--threshold',
        type=float,
        default=None,
        help='Similarity threshold for graph coloring (default: prompt user)'
    )
    
    parser.add_argument(
        '--min-cluster-size',
        type=int,
        default=2,
        help='Minimum cluster size to include in cluster graph (default: 2)'
    )
    
    parser.add_argument(
        '--collection',
        type=str,
        default='python_codebase',
        help='ChromaDB collection name (default: python_codebase)'
    )
    
    parser.add_argument(
        '--embedding',
        choices=['gemini', 'sentence-transformers'],
        default='gemini',
        help='Embedding model to use (default: gemini)'
    )
    
    parser.add_argument(
        '--skip-extraction',
        action='store_true',
        help='Skip AST extraction (use existing JSON file)'
    )
    
    parser.add_argument(
        '--skip-import',
        action='store_true',
        help='Skip ChromaDB import (use existing database)'
    )
    
    parser.add_argument(
        '--skip-similarity',
        action='store_true',
        help='Skip similarity search (use existing similarity_results.json)'
    )
    
    parser.add_argument(
        '--json-file',
        type=str,
        help='Path to existing JSON file (if skipping extraction)'
    )
    
    parser.add_argument(
        '--show-thinking',
        action='store_true',
        help='Show CrewAI thinking/verbose output during cluster analysis (default: False)'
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
    
    args = parser.parse_args()
    
    # Get script directory
    script_dir = Path(__file__).parent.absolute()
    
    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("-"*60)
    banner1 = pyfiglet.figlet_format("Refractor",font="ansi_shadow")
    print(banner1)


    banner = pyfiglet.figlet_format("Radar <->", font="ansi_shadow")
    colored_banner = f"\033[38;5;117m{banner}\033[0m"

    print(colored_banner)
    print("-"*60)
    print(f"Codebase: {args.codebase_path}")
    print(f"Output directory: {output_dir}")
    print()
    
    # Check dependencies
    if not check_dependencies():
        print("\n⚠ Please install missing dependencies first.")
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)
    
    # Step 1: Extract AST to JSON
    json_file = args.json_file or output_dir / "codebase_ast.json"
    
    if not args.skip_extraction:
        if not Path(args.codebase_path).exists():
            print(f"✗ Error: Codebase path does not exist: {args.codebase_path}")
            sys.exit(1)
        
        print("\n" + "-"*60)
        print("STEP 1: Extracting AST from codebase")
        print("-"*60)
        
        cmd = [
            sys.executable,
            str(script_dir / "ast_extractor.py"),
            args.codebase_path,
            "--format", "json",
            "--output", str(json_file)
        ]
        
        if not run_command(cmd, "AST Extraction"):
            print("✗ AST extraction failed. Exiting.")
            sys.exit(1)
        
        print(f"✓ AST extracted to {json_file}")
    else:
        if args.json_file:
            json_file = Path(args.json_file)
        if not json_file.exists():
            print(f"✗ Error: JSON file not found: {json_file}")
            sys.exit(1)
        print(f"✓ Using existing JSON file: {json_file}")
    
    # Step 2: Import to ChromaDB
    chroma_db_dir = output_dir / "chroma_db"
    
    if not args.skip_import:
        print("\n" + "-"*60)
        print("STEP 2: Importing to ChromaDB with embeddings")
        print("-"*60)
        
        cmd = [
            sys.executable,
            str(script_dir / "chroma_ast_importer.py"),
            str(json_file),
            "--collection", args.collection,
            "--persist_dir", str(chroma_db_dir),
            "--embedding", args.embedding
        ]
        
        if not run_command(cmd, "ChromaDB Import"):
            print("✗ ChromaDB import failed. Exiting.")
            sys.exit(1)
        
        print(f"✓ Data imported to ChromaDB at {chroma_db_dir}")
    else:
        if not chroma_db_dir.exists():
            print(f"✗ Error: ChromaDB directory not found: {chroma_db_dir}")
            sys.exit(1)
        print(f"✓ Using existing ChromaDB at {chroma_db_dir}")
    
    # Step 3: Similarity Search
    similarity_json = output_dir / "similarity_results.json"
    
    if not args.skip_similarity:
        print("\n" + "-"*60)
        print("STEP 3: Finding similarity relationships")
        print("-"*60)
        
        cmd = [
            sys.executable,
            str(script_dir / "similarity_search.py"),
            "--collection", args.collection,
            "--persist-dir", str(chroma_db_dir),
            "--output", str(similarity_json)
        ]
        
        if not run_command(cmd, "Similarity Search"):
            print("✗ Similarity search failed. Exiting.")
            sys.exit(1)
        
        print(f"✓ Similarity results saved to {similarity_json}")
    else:
        if not similarity_json.exists():
            print(f"✗ Error: Similarity results file not found: {similarity_json}")
            sys.exit(1)
        print(f"✓ Using existing similarity results: {similarity_json}")
    
    # Step 4: Generate Dependency Graph
    print("\n" + "-"*60)
    print("STEP 4: Generating dependency graph")
    print("-"*60)
    
    # Get threshold from user if not provided
    threshold = args.threshold
    if threshold is None:
        print("\nEnter similarity threshold for graph coloring (0.0 - 1.0)")
        print("Functions with more similar functions above this threshold will be colored differently.")
        print("Recommended: 0.7")
        while True:
            try:
                threshold_input = input("Threshold (default 0.7): ").strip()
                if not threshold_input:
                    threshold = 0.7
                else:
                    threshold = float(threshold_input)
                if 0.0 <= threshold <= 1.0:
                    break
                else:
                    print("Please enter a value between 0.0 and 1.0")
            except ValueError:
                print("Please enter a valid number")
    
    graph_output = output_dir / "dependency_graph.png"
    graph_pkl = output_dir / "dependency_graph.pkl"
    
    cmd = [
        sys.executable,
        str(script_dir / "function_dependency_graph.py"),
        str(json_file),
        "--json",
        "--output", str(graph_output),
        "--similarity-json", str(similarity_json),
        "--similarity-threshold", str(threshold),
        "--save-graph", str(graph_pkl)
    ]
    
    if not run_command(cmd, "Dependency Graph Generation"):
        print("✗ Graph generation failed.")
        sys.exit(1)
    
    print(f"✓ Dependency graph saved to {graph_output}")
    print(f"✓ Graph data saved to {graph_pkl}")
    
    # Step 5: Generate Similarity Cluster Graph
    print("\n" + "-"*60)
    print("STEP 5: Generating similarity cluster graph")
    print("-"*60)
    
    cluster_graph_output = output_dir / "similarity_cluster_graph.png"
    clusters_json = output_dir / "clusters.json"
    
    cmd = [
        sys.executable,
        str(script_dir / "similarity_cluster_graph.py"),
        str(similarity_json),
        "--threshold", str(threshold),
        "--output", str(cluster_graph_output),
        "--clusters-json", str(clusters_json),
        "--min-cluster-size", str(args.min_cluster_size)
    ]
    
    if not run_command(cmd, "Similarity Cluster Graph Generation"):
        print("✗ Cluster graph generation failed.")
        sys.exit(1)
    
    print(f"✓ Similarity cluster graph saved to {cluster_graph_output}")
    print(f"✓ Clusters data saved to {clusters_json}")
    
    # Step 6: Analyze Clusters with AI Agent
    print("\n" + "-"*60)
    print("STEP 6: Analyzing clusters with AI Agent")
    print("-"*60)
    
    cluster_analysis_output = output_dir / "cluster_analysis.txt"
    
    # Get the original codebase path (not output dir)
    codebase_path = args.codebase_path
    if not os.path.isabs(codebase_path):
        codebase_path = os.path.abspath(codebase_path)
    
    cmd = [
        sys.executable,
        str(script_dir / "cluster_analyzer_agent.py"),
        str(clusters_json),
        "--ast-json", str(json_file),
        "--similarity-json", str(similarity_json),
        "--codebase-path", codebase_path,
        "--threshold", str(threshold),
        "--output", str(cluster_analysis_output)
    ]
    
    # Add flags if requested
    if args.show_thinking:
        cmd.append("--show-thinking")
    if args.show_diff:
        cmd.append("--show-diff")
    if args.apply_refactor:
        cmd.append("--apply-refactor")
    
    if not run_command(cmd, "Cluster Analysis with AI Agent"):
        print("✗ Cluster analysis failed.")
        # Don't exit, as this is optional
    else:
        print(f"✓ Cluster analysis saved to {cluster_analysis_output}")
    
    # Summary
    print("\n" + "-"*60)
    print("WORKFLOW COMPLETE!")
    print("-"*60)
    print(f"\nGenerated files in {output_dir}:")
    print(f"  - {json_file.name} (AST extraction)")
    print(f"  - {chroma_db_dir.name}/ (ChromaDB database)")
    print(f"  - {similarity_json.name} (Similarity results)")
    print(f"  - {graph_output.name} (Dependency graph)")
    print(f"  - {graph_pkl.name} (Graph data for later use)")
    print(f"  - {cluster_graph_output.name} (Similarity cluster graph)")
    print(f"  - {clusters_json.name} (Clusters data)")
    if cluster_analysis_output.exists():
        print(f"  - {cluster_analysis_output.name} (AI cluster analysis)")
    print("\n✓ All done!")


if __name__ == "__main__":
    main()

