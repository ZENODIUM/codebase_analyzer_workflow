# Codebase Analyzer - Complete Workflow

A complete workflow tool that analyzes a Python codebase end-to-end:
1. Extracts AST structure to JSON
2. Imports to ChromaDB with embeddings
3. Finds similarity relationships
4. Generates visual dependency graph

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
- `dependency_graph.png` - Visual dependency graph
- `dependency_graph.pkl` - Graph data (NetworkX format)

## Workflow Steps

1. **AST Extraction**: Parses Python files and extracts functions, classes, variables, calls
2. **ChromaDB Import**: Creates embeddings and stores in vector database
3. **Similarity Search**: Finds top 5 similar functions for each function
4. **Graph Generation**: Creates visual graph colored by similarity scores

## Graph Colors

Nodes are colored based on how many of their top 5 similar functions exceed the threshold:
- **Green**: 0 similar functions above threshold
- **Dark Yellow**: 1 similar function above threshold
- **Yellow Orange**: 2 similar functions above threshold
- **Orange**: 3 similar functions above threshold
- **Orange Red**: 4 similar functions above threshold
- **Red**: 5 similar functions above threshold

