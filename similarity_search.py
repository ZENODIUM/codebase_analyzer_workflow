#!/usr/bin/env python3
"""
Similarity Search Script for ChromaDB

For each document in the collection, finds the top 5 most similar documents
and stores the results in a JSON file.
"""

import json
import chromadb
import argparse
import os
from typing import Dict, List, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def find_similar_documents(
    collection_name: str = "python_codebase",
    persist_dir: str = "./chroma_db",
    top_k: int = 5,
    output_file: str = "similarity_results.json"
):
    """
    Find top K similar documents for each document in the collection.
    
    Args:
        collection_name: Name of the ChromaDB collection
        persist_dir: Path to ChromaDB database directory
        top_k: Number of similar documents to find (default: 5)
        output_file: Output JSON file path
    """
    print(f"Connecting to ChromaDB at {persist_dir}...")
    client = chromadb.PersistentClient(path=persist_dir)
    
    try:
        collection = client.get_collection(name=collection_name)
        print(f"✓ Connected to collection: {collection_name}")
    except Exception as e:
        print(f"✗ Error: Collection '{collection_name}' not found: {e}")
        return
    
    # Get all documents
    print("Fetching all documents...")
    all_data = collection.get(include=["documents", "metadatas", "embeddings"])
    
    ids = all_data['ids']
    documents = all_data['documents']
    metadatas = all_data.get('metadatas', [])
    embeddings = all_data.get('embeddings', [])
    
    total = len(ids)
    print(f"✓ Found {total} documents")
    
    # Check if embeddings exist and are not empty
    if embeddings is None or len(embeddings) == 0:
        print("✗ Error: No embeddings found in collection. Please re-import with embeddings.")
        return
    
    # Check if first embedding is valid
    if len(embeddings[0]) == 0:
        print("✗ Error: Embeddings are empty. Please re-import with embeddings.")
        return
    
    print(f"✓ Found embeddings (dimension: {len(embeddings[0])})")
    print(f"\nPerforming similarity search for each document (top {top_k})...")
    print("This may take a while...\n")
    
    # Dictionary to store results: {document_id: [{"id": similar_id, "score": similarity_score}, ...]}
    similarity_results = {}
    
    # Process each document
    for i, doc_id in enumerate(ids):
        try:
            # Use query to find similar documents
            # We query using the document's own embedding to find similar ones
            doc_embedding = embeddings[i]
            
            # Query for top_k+1 because the document itself will be in the results
            results = collection.query(
                query_embeddings=[doc_embedding],
                n_results=top_k + 1,  # +1 because the document itself will be most similar
                include=["documents", "metadatas", "distances"]
            )
            
            # Extract similar documents (excluding the document itself)
            similar_docs = []
            result_ids = results['ids'][0]
            result_distances = results['distances'][0] if results.get('distances') else []
            
            for j, similar_id in enumerate(result_ids):
                # Skip the document itself (distance will be 0 or very small)
                if similar_id == doc_id:
                    continue
                
                # ChromaDB returns distances (lower = more similar)
                # Convert distance to similarity score (1 / (1 + distance))
                distance = result_distances[j] if j < len(result_distances) else 0.0
                similarity_score = 1.0 / (1.0 + distance) if distance > 0 else 1.0
                
                similar_docs.append({
                    "id": similar_id,
                    "score": round(similarity_score, 6)  # Round to 6 decimal places
                })
                
                # Stop when we have top_k similar documents
                if len(similar_docs) >= top_k:
                    break
            
            similarity_results[doc_id] = similar_docs
            
            # Progress indicator
            if (i + 1) % 10 == 0 or (i + 1) == total:
                print(f"  Processed {i + 1}/{total} documents...", end='\r')
                
        except Exception as e:
            print(f"\n✗ Error processing document {doc_id}: {e}")
            similarity_results[doc_id] = []
    
    print(f"\n✓ Completed similarity search for all {total} documents")
    
    # Save results to JSON file
    print(f"\nSaving results to {output_file}...")
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(similarity_results, f, indent=2, ensure_ascii=False)
        print(f"✓ Results saved to {output_file}")
        
        # Print summary statistics
        print("\n" + "="*60)
        print("Summary:")
        print(f"  Total documents: {total}")
        print(f"  Documents with similar matches: {sum(1 for v in similarity_results.values() if len(v) > 0)}")
        print(f"  Average similar documents per doc: {sum(len(v) for v in similarity_results.values()) / total:.2f}")
        print("="*60)
        
        # Show a sample result
        if similarity_results:
            sample_id = list(similarity_results.keys())[0]
            sample_result = similarity_results[sample_id]
            print(f"\nSample result for '{sample_id}':")
            for item in sample_result[:3]:  # Show first 3
                print(f"  - {item['id']}: similarity = {item['score']:.4f}")
            if len(sample_result) > 3:
                print(f"  ... and {len(sample_result) - 3} more")
                
    except Exception as e:
        print(f"✗ Error saving results: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Find top K similar documents for each document in ChromaDB collection"
    )
    parser.add_argument(
        "--collection",
        default="python_codebase",
        help="ChromaDB collection name (default: python_codebase)"
    )
    parser.add_argument(
        "--persist-dir",
        default="./chroma_db",
        help="ChromaDB database directory (default: ./chroma_db)"
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of similar documents to find (default: 5)"
    )
    parser.add_argument(
        "--output",
        default="similarity_results.json",
        help="Output JSON file path (default: similarity_results.json)"
    )
    
    args = parser.parse_args()
    
    find_similar_documents(
        collection_name=args.collection,
        persist_dir=args.persist_dir,
        top_k=args.top_k,
        output_file=args.output
    )


if __name__ == "__main__":
    main()

