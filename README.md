# AI-Powered Codebase Analyzer & Refactoring Assistant
<img width="672" height="362" alt="image" src="https://github.com/user-attachments/assets/2f76652b-6818-4d9f-b794-269d8e6c95e6" />

## Project Overview

- **End-to-end codebase analysis pipeline** that identifies code duplication and suggests refactoring opportunities
- **AST-based code structure extraction** with comprehensive metadata (functions, classes, variables, calls, decorators)
- **Vector database integration** using ChromaDB with Gemini embeddings for semantic similarity search
- **AI-powered cluster analysis** using CrewAI with Google Gemini for intelligent refactoring recommendations
- **Visual graph generation** showing dependency relationships and similarity clusters
- **Automated refactoring suggestions** with code diffs, impact analysis, and risk assessment

## Unique Features

- **Semantic Code Similarity**: Uses Gemini embeddings to find functionally similar code beyond syntax matching
- **Multi-level Analysis**: AST extraction → Vector embeddings → Similarity clustering → AI analysis
- **Intelligent Clustering**: Groups similar functions using graph theory (connected components)
- **AI Agent Integration**: CrewAI agent with custom tools for code analysis and refactoring suggestions
- **Visual Dependency Mapping**: Color-coded graphs showing function relationships and similarity scores
- **Automated Code Change Extraction**: Parses AI output to extract actual code modifications
- **Flexible Embedding Options**: Supports both Gemini and sentence-transformers models
- **Incremental Processing**: Skip steps to resume from intermediate results
- **Production-Ready**: Error handling, progress tracking, and comprehensive output formats

## Architecture

```mermaid
graph TB
    A[Python Codebase] --> B[AST Extractor]
    B --> C[AST JSON<br/>Functions, Classes, Variables]
    C --> D[ChromaDB Importer]
    D --> E[Vector Database<br/>with Embeddings]
    E --> F[Similarity Search]
    F --> G[Similarity Results JSON]
    G --> H[Dependency Graph Generator]
    G --> I[Cluster Graph Generator]
    H --> J[Dependency Graph PNG<br/>Function Call Relationships]
    I --> K[Cluster Graph PNG<br/>Similarity Clusters]
    G --> L[Cluster Analyzer Agent]
    C --> L
    L --> M[CrewAI + Gemini LLM]
    M --> N[Refactoring Analysis]
    N --> O[Code Changes Extraction]
    O --> P[Colorized Diffs<br/>Green: Additions, Red: Deletions]
    
    style A fill:#e1f5ff
    style E fill:#fff4e1
    style M fill:#ffe1f5
    style J fill:#e1ffe1
    style K fill:#e1ffe1
    style P fill:#ffe1e1
```

## Visualizations

### Dependency Graph

<img width="5970" height="4781" alt="dependency_graph" src="https://github.com/user-attachments/assets/a2fe3cda-6594-4353-a702-d325a657a5a5" />



**What it shows:**
- Function call relationships (which functions call which)
- Node colors indicate similarity levels (Green = unique, Red = highly similar)
- Edge direction shows function dependencies
- Helps understand code structure and identify tightly coupled functions

**How to read:**
- Green nodes = unique functions with no similar code
- Red nodes = functions with many similar counterparts (candidates for refactoring)
- Arrows = function A calls function B
- Node size = number of function calls made

### Similarity Cluster Graph

<img width="5970" height="4781" alt="similarity_cluster_graph" src="https://github.com/user-attachments/assets/86514b3a-5eda-4b6a-8536-c3134aac9e18" />

**What it shows:**
- Similarity clusters (functions grouped by semantic similarity)
- Connected components represent refactoring opportunities
- Edge weights indicate similarity scores above threshold
- Only clusters with 2+ functions are displayed

**How to read:**
- Each colored group = a cluster of similar functions
- Edges connect functions with similarity > threshold
- Thicker edges = higher similarity scores
- Isolated nodes = unique functions with no similar code

### ChromaDB Vector Database
<img width="1879" height="777" alt="image" src="https://github.com/user-attachments/assets/4362f3e5-cd95-4974-bbf4-03f11b968cbb" />



**What it contains:**
- **Documents**: Each function stored as a document with full source code
- **Embeddings**: 768-dimensional vectors (Gemini embeddings) representing semantic meaning
- **Metadata**: Function IDs, file paths, line numbers, AST information
- **Collections**: Organized by codebase for multi-project support

**How it works:**
- Functions are embedded using Gemini's embedding model
- Vectors capture semantic similarity (not just syntax)
- Fast nearest-neighbor search finds similar code
- Supports batch queries for efficient similarity search

**Example document structure:**
```json
{
  "id": "sample_project/api.py::APIClient.get",
  "metadata": {
    "file_path": "sample_project/api.py",
    "function_name": "get",
    "class_name": "APIClient",
    "line": 15,
    "code": "def get(self, url): ..."
  },
  "embedding": [0.123, 0.456, ...]  // 768-dim vector
}
```

## File Structure & Components

### Core Workflow Files

- **`codebase_analyzer.py`** - Main orchestrator script
  - Runs complete analysis pipeline
  - Handles command-line arguments
  - Coordinates all analysis steps
  - Supports incremental processing with skip flags

- **`ast_extractor.py`** - AST parser and symbol extractor
  - Parses Python files using AST module
  - Extracts functions, classes, methods, variables
  - Captures decorators, type hints, docstrings
  - Outputs structured JSON with scope information

- **`chroma_ast_importer.py`** - Vector database importer
  - Creates ChromaDB collections
  - Generates embeddings using Gemini or sentence-transformers
  - Stores function code with metadata
  - Handles batch imports and error recovery

- **`similarity_search.py`** - Similarity finder
  - Performs vector similarity search for each function
  - Finds top-K most similar functions
  - Calculates cosine similarity scores
  - Exports results to JSON format

### Graph Generation Files

- **`function_dependency_graph.py`** - Dependency graph generator
  - Builds directed graph from function calls
  - Colors nodes based on similarity scores
  - Uses NetworkX for graph operations
  - Exports PNG visualization with Graphviz

- **`similarity_cluster_graph.py`** - Cluster graph generator
  - Creates undirected graph from similarity relationships
  - Identifies connected components (clusters)
  - Filters by cluster size and threshold
  - Visualizes clusters with different colors

### AI Analysis Files

- **`cluster_analyzer_agent.py`** - AI-powered cluster analyzer
  - Uses CrewAI framework with Gemini LLM
  - Custom tools for code metadata and source retrieval
  - Analyzes clusters for refactoring opportunities
  - Generates detailed refactoring plans with code changes
  - Supports colorized diff output (green/red)
  - Flags: `--show-warnings`, `--show-agent-output`, `--show-diff`, `--apply-refactor`

- **`refactor_applier.py`** - Code change extractor and applier
  - Parses AI analysis output to extract code changes
  - Generates unified diffs
  - Applies refactoring changes to source files
  - Saves code changes to JSON

### Utility Files

- **`viewer.py`** - ChromaDB viewer utility
  - Interactive viewer for exploring vector database
  - Displays documents, embeddings, and metadata
  - Useful for debugging and inspection

##  Quick Start

### Prerequisites
```powershell
pip install -r requirements.txt
pip install crewai crewai-tools
```

### Environment Setup
Create `.env` file:
```
GEMINI_API_KEY=your_api_key_here
```
Get API key from: https://aistudio.google.com/app/apikey

### Basic Usage
```powershell
# Run complete analysis pipeline
python codebase_analyzer.py sample_project

# Run with custom threshold
python codebase_analyzer.py sample_project --threshold 0.75

# Use sentence-transformers instead of Gemini
python codebase_analyzer.py sample_project --embedding sentence-transformers
```

### AI Cluster Analysis
```powershell
# Analyze clusters with AI agent
python cluster_analyzer_agent.py \
    analysis_output/clusters.json \
    --ast-json analysis_output/codebase_ast.json \
    --similarity-json analysis_output/similarity_results.json \
    --codebase-path sample_project \
    --threshold 0.7 \
    --output analysis_output/cluster_analysis.json

# Show colorized diffs
python cluster_analyzer_agent.py ... --show-diff

# Show agent thinking process
python cluster_analyzer_agent.py ... --show-thinking

# Apply refactoring changes
python cluster_analyzer_agent.py ... --apply-refactor
```

##  Output Files

All outputs saved to `analysis_output/` directory:

- **`codebase_ast.json`** - Complete AST structure with all symbols
- **`chroma_db/`** - ChromaDB vector database directory
- **`similarity_results.json`** - Top-K similar functions for each function
- **`dependency_graph.png`** - Visual dependency graph
- **`dependency_graph.pkl`** - NetworkX graph object (for programmatic access)
- **`similarity_cluster_graph.png`** - Visual cluster graph
- **`clusters.json`** - Cluster data with similarity metrics
- **`cluster_analysis.txt`** - AI-generated refactoring analysis
- **`code_changes.json`** - Extracted code modifications

##  Workflow Steps

1. **AST Extraction** → Parse Python files, extract symbols to JSON
2. **ChromaDB Import** → Generate embeddings, store in vector database
3. **Similarity Search** → Find top 5 similar functions for each function
4. **Dependency Graph** → Visualize function call relationships
5. **Cluster Graph** → Visualize similarity clusters
6. **AI Analysis** → Analyze clusters with AI agent for refactoring suggestions

##  Graph Color Schemes

### Dependency Graph Node Colors
- **Green**: 0 similar functions above threshold (unique code)
- **Dark Yellow**: 1 similar function
- **Yellow Orange**: 2 similar functions
- **Orange**: 3 similar functions
- **Orange Red**: 4 similar functions
- **Red**: 5 similar functions (high duplication)

### Cluster Graph
- Each cluster shown in different color
- Only clusters with 2+ functions displayed
- Edge thickness indicates similarity strength

##  AI Agent Capabilities

The cluster analyzer agent provides:

- **Cluster Type Classification**: Categorizes function groups
- **Similarity Analysis**: Detailed similarity score breakdown
- **Behavior Comparison**: Shared behaviors vs differences
- **Unified Function Proposal**: Suggested refactored function signature
- **Refactor Plan**: Step-by-step refactoring instructions
- **Code Changes**: Original → Modified code with diffs
- **Impact Analysis**: Functions, files, call sites affected
- **Risk Assessment**: LOW/MEDIUM/HIGH risk levels
- **Test Suggestions**: Recommended test cases
- **Lines Removed**: Estimated code reduction

##  Advanced Options

### Skip Steps (Resume from Intermediate Results)
```powershell
# Skip extraction, use existing JSON
python codebase_analyzer.py sample_project --skip-extraction --json-file existing.json

# Skip import, use existing ChromaDB
python codebase_analyzer.py sample_project --skip-import

# Skip similarity search, use existing results
python codebase_analyzer.py sample_project --skip-similarity
```

### Custom Configuration
```powershell
# Custom output directory
python codebase_analyzer.py sample_project --output-dir ./my_results

# Custom collection name
python codebase_analyzer.py sample_project --collection my_codebase

# Minimum cluster size
python codebase_analyzer.py sample_project --min-cluster-size 3
```

##  Example Output

### Cluster Analysis Format
```
=== CLUSTER 1 RESULT =========================================

Functions:
  - sample_project/api.py::APIClient.get
  - sample_project/http_client.py::HTTPClient.fetch

Cluster Type: HTTP JSON fetch helpers

Similarity Analysis:
  Average similarity: 0.87
  Functions are highly similar in structure and purpose

Behavior Comparison:
  - Shared behavior: HTTP GET requests, JSON parsing, error handling
  - Differences: Different class contexts, slight parameter variations

Unified Function (proposed):
  def fetch_json(url: str, headers: dict = None) -> dict:
      """Unified HTTP JSON fetcher"""

Refactor Plan:
  1. Create shared utility function
  2. Update both classes to use shared function
  3. Remove duplicate implementations

Code Changes:
  [Detailed code diffs with colorization]

Impact:
  - Functions: 2
  - Files touched: 2
  - Call sites affected: 5

Risk Level: LOW

Estimated Lines Removed: 15

Suggested Tests:
  - Test unified function with various URLs
  - Test error handling scenarios
  - Test with different header configurations

==============================================================
```

##  Technical Stack

- **Python 3.8+** - Core language
- **AST Module** - Code parsing
- **ChromaDB** - Vector database
- **Google Gemini** - Embeddings and LLM
- **CrewAI** - AI agent framework
- **NetworkX** - Graph operations
- **Matplotlib/Graphviz** - Graph visualization
- **sentence-transformers** - Alternative embedding model

##  Key Technologies

- **Semantic Search**: Vector similarity using cosine distance
- **Graph Theory**: Connected components for clustering
- **AST Parsing**: Deep code structure analysis
- **AI Agents**: Multi-tool agent for code analysis
- **Code Generation**: Automated refactoring suggestions

##  Use Cases

- **Code Review**: Identify duplicate code before merge
- **Refactoring**: Find opportunities to reduce code duplication
- **Technical Debt**: Measure and visualize code similarity
- **Onboarding**: Understand codebase structure through graphs
- **Maintenance**: Identify tightly coupled functions
- **Quality Assurance**: Automated code quality analysis

##  Environment Variables

- **`GEMINI_API_KEY`** - Required for Gemini embeddings and LLM


## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👥 Contributors

- **Devin Dawson** - Project creator and main developer
- **Midhili Asok** - Contributor
