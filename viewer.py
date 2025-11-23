import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
import pandas as pd 
import streamlit as st
import sys
import os

pd.set_option('display.max_columns', 4)

def view_collections(dir):
    st.markdown("### DB Path: %s" % dir)

    try:
        client = chromadb.PersistentClient(path=dir)
        
        collections = client.list_collections()
        st.header("Collections")
        
        if not collections:
            st.warning("No collections found in this database.")
            return

        for collection in collections:
            try:
                # Explicitly request embeddings when getting data
                data = collection.get(include=["documents", "metadatas", "embeddings"])

                ids = data['ids']
                embeddings = data.get("embeddings", [])
                metadata = data.get("metadatas", [])
                documents = data.get("documents", [])

                # Create a more readable dataframe
                df_data = {
                    'id': ids,
                    'document': documents,
                }
                
                # Add embeddings column (show first few values as preview)
                has_embeddings = embeddings is not None and len(embeddings) > 0
                if has_embeddings:
                    try:
                        df_data['embedding_preview'] = [
                            f"[{len(emb)} dims] {str(list(emb[:5]))}..." if len(emb) > 5 else str(list(emb))
                            for emb in embeddings
                        ]
                    except Exception as e:
                        df_data['embedding_preview'] = [f"Embedding {i+1}" for i in range(len(ids))]
                
                # Add metadata columns if available
                if metadata:
                    for i, meta in enumerate(metadata):
                        if isinstance(meta, dict):
                            for key, value in meta.items():
                                if key not in df_data:
                                    df_data[key] = [None] * len(ids)
                                df_data[key][i] = value
                
                df = pd.DataFrame(df_data)
                
                st.markdown(f"### Collection: **{collection.name}** ({len(ids)} items)")
                
                # Show summary stats
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Items", len(ids))
                with col2:
                    st.metric("Has Embeddings", "Yes" if has_embeddings else "No")
                with col3:
                    if has_embeddings:
                        try:
                            emb_dim = len(embeddings[0]) if isinstance(embeddings[0], (list, tuple)) else "N/A"
                            st.metric("Embedding Dim", emb_dim)
                        except:
                            st.metric("Embedding Dim", "N/A")
                    else:
                        st.metric("Embedding Dim", "N/A")
                with col4:
                    st.metric("Has Metadata", "Yes" if metadata and len(metadata) > 0 else "No")
                
                # Display the dataframe
                st.dataframe(df, use_container_width=True, height=400)
                
                # Search functionality
                st.markdown("#### Search")
                search_term = st.text_input(f"Search in {collection.name}", key=f"search_{collection.name}")
                if search_term and len(search_term) > 0:
                    try:
                        # Convert to string to avoid numpy array issues
                        mask1 = df['document'].astype(str).str.contains(search_term, case=False, na=False)
                        mask2 = df['id'].astype(str).str.contains(search_term, case=False, na=False)
                        filtered_df = df[mask1 | mask2]
                        st.dataframe(filtered_df, use_container_width=True)
                    except Exception as e:
                        st.warning(f"Search error: {str(e)}")
                        st.dataframe(df, use_container_width=True)
                    
            except Exception as e:
                st.error(f"Error loading collection {collection.name}: {str(e)}")
                
    except Exception as e:
        st.error(f"Error connecting to database: {str(e)}")
        st.info("Make sure the database path is correct and the database exists.")

# Main Streamlit app
st.title("ChromaDB Viewer")

# Try to get path from command line arguments first
db_path = None
if len(sys.argv) > 1:
    db_path = sys.argv[1]

# If not provided, use text input or default
if not db_path:
    # Default path based on your project structure
    default_path = r"E:\aie2\aie-hackathon-chromadb-scripts\chroma_db"
    db_path = st.text_input("Database Path", value=default_path)

if db_path:
    if os.path.exists(db_path):
        view_collections(db_path)
    else:
        st.error(f"Database path does not exist: {db_path}")
        st.info("Please enter a valid path to your ChromaDB database directory.")
else:
    st.info("Please enter a database path to view collections.")