# Codebase Analyzer - Complete Workflow

A complete workflow tool that analyzes a Python codebase end-to-end:
1. Extracts AST structure to JSON
2. Imports to ChromaDB with embeddings
3. Finds similarity relationships
4. Generates visual dependency graph
5. Generates similarity cluster graph
6. Analyzes clusters with AI Agent for refactoring suggestions

## Setup

1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

2. **Set up Google Gemini API key:**
   Create a `.env` file in this directory:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```
   Get your API key from: https://aistudio.google.com/app/apikey

3. **Install CrewAI:**
   ```powershell
   pip install crewai crewai-tools
   ```
   Note: CrewAI will use your default LLM provider (set OPENAI_API_KEY or GEMINI_API_KEY in .env)

## Usage

### Basic Usage:
```powershell
python codebase_analyzer.py sample_project
```

### With Custom Options:
```powershell
# Custom output directory
python codebase_analyzer.py sample_project --output-dir ./my_results

# Custom similarity threshold
python codebase_analyzer.py sample_project --threshold 0.75

# Use sentence-transformers instead of Gemini
python codebase_analyzer.py sample_project --embedding sentence-transformers
```

### Skip Steps (if you already have intermediate files):
```powershell
# Skip extraction, use existing JSON
python codebase_analyzer.py sample_project --skip-extraction --json-file existing.json

# Skip import, use existing ChromaDB
python codebase_analyzer.py sample_project --skip-import

# Skip similarity search, use existing results
python codebase_analyzer.py sample_project --skip-similarity
```

## Output

All files are saved in the `analysis_output` directory (or custom `--output-dir`):

- `codebase_ast.json` - AST extraction results
- `chroma_db/` - ChromaDB database with embeddings
- `similarity_results.json` - Similarity relationships
- `dependency_graph.png` - Visual dependency graph (function call relationships)
- `dependency_graph.pkl` - Graph data (NetworkX format)
- `similarity_cluster_graph.png` - Similarity cluster graph (functions grouped by similarity)
- `clusters.json` - Cluster data with similarity metrics
- `cluster_analysis.txt` - AI-generated refactoring analysis for each cluster

## Workflow Steps

1. **AST Extraction**: Parses Python files and extracts functions, classes, variables, calls
2. **ChromaDB Import**: Creates embeddings and stores in vector database
3. **Similarity Search**: Finds top 5 similar functions for each function
4. **Dependency Graph**: Creates visual graph showing function call relationships, colored by similarity scores
5. **Similarity Cluster Graph**: Creates undirected graph showing similarity clusters (connected components)
6. **AI Cluster Analysis**: Uses Google ADK Agent to analyze each cluster and provide refactoring recommendations

## Graph Types

### Dependency Graph (`dependency_graph.png`)
Shows function call relationships (which functions call which other functions).
Nodes are colored based on how many of their top 5 similar functions exceed the threshold:
- **Green**: 0 similar functions above threshold
- **Dark Yellow**: 1 similar function above threshold
- **Yellow Orange**: 2 similar functions above threshold
- **Orange**: 3 similar functions above threshold
- **Orange Red**: 4 similar functions above threshold
- **Red**: 5 similar functions above threshold

### Similarity Cluster Graph (`similarity_cluster_graph.png`)
Shows similarity relationships as an undirected graph. Functions are connected if their similarity score is above the threshold. The graph shows connected components (clusters) where functions are grouped by similarity. Only clusters with 2 or more functions are shown.

### AI Cluster Analysis (`cluster_analysis.txt`)
For each cluster, the AI Agent analyzes:
- **Cluster Type**: Categorizes the type of functions in the cluster
- **Redundancy**: Determines if functions are redundant
- **Similarity Metrics**: Average, min, max similarity scores
- **Behavior Comparison**: Shared behaviors and differences
- **Refactor Plan**: Step-by-step refactoring recommendations
- **Impact Analysis**: Functions, files, and call sites affected
- **Risk Assessment**: LOW/MEDIUM/HIGH risk level
- **Test Suggestions**: Recommended test cases

The agent uses tools to:
- Get function metadata from AST
- Retrieve function source code
- Find all call sites
- Access similarity scores

Example output format:
```
=== CLUSTER 1 RESULT =========================================
Functions:
  - sample_project/api.py::APIClient.get
  - sample_project/http_client.py::HTTPClient.fetch
Cluster Type: HTTP JSON fetch helpers
Redundant? YES
...
==============================================================
```

