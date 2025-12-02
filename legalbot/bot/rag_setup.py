# bot/rag_setup.py

import os
import faiss
import pandas as pd
from sentence_transformers import SentenceTransformer
import google.generativeai as genai
from django.conf import settings 
import numpy as np

# -------------------------------
# Paths and File Checks
# -------------------------------
BASE_DIR = settings.BASE_DIR 
# IMPORTANT: Ensure these files are physically located inside your 'bot' app directory
INDEX_PATH = os.path.join(BASE_DIR, 'bot', "law_faiss.index")
CSV_PATH = os.path.join(BASE_DIR, 'bot', "law_mapping.csv")

# Global variables for loaded assets
faiss_index = None
df = None
embed_model = None
llm_model = None

# -------------------------------
# Load Assets
# -------------------------------
try:
    if not os.path.exists(INDEX_PATH) or not os.path.exists(CSV_PATH):
        print(f"FATAL RAG SETUP: Missing files. Index expected at: {INDEX_PATH}")
        df = pd.DataFrame({'text': ["RAG system files missing."]})
    else:
        # Load FAISS index and mapping
        faiss_index = faiss.read_index(INDEX_PATH)
        df = pd.read_csv(CSV_PATH)
        print("RAG Assets loaded successfully.")

    # Load embedding model
    embed_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    
    # Setup Gemini LLM Client 
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") 
    if not GEMINI_API_KEY:
        # NOTE: Using a placeholder key here is NOT secure. Should be loaded from .env/settings
        GEMINI_API_KEY = "AIzaSyBx8fBsl3rEsveG3-v7uHLi6Eupq-2lcJ0"

    genai.configure(api_key=GEMINI_API_KEY)
    llm_model = genai.GenerativeModel("gemini-2.5-flash") 
    print("Gemini LLM initialized successfully.")

except Exception as e:
    print(f"FATAL RAG ERROR: Could not load RAG assets or initialize Gemini: {e}")
    faiss_index = None
    df = pd.DataFrame({'text': ["FATAL ERROR: RAG components failed to load."]})
    llm_model = None


# -------------------------------
# FAISS search function
# -------------------------------
def search_faiss(query, k=3):
    """Search FAISS index for top-k matches."""
    if faiss_index is None or embed_model is None or df is None:
        return ["RAG System is offline. Check backend console for loading errors."]
        
    try:
        # Encode query vector and cast to float32 for FAISS compatibility
        query_vec = embed_model.encode([query]).astype('float32')
        distances, indices = faiss_index.search(query_vec, k)
        
        # Filter out invalid indices (e.g., -1 or indices beyond DataFrame length)
        valid_indices = [i for i in indices[0] if 0 <= i < len(df)]
        if not valid_indices:
             return ["No relevant vector matches found."]

        return [df.iloc[i]["text"] for i in valid_indices]
    except Exception as e:
        print(f"Error during FAISS search: {e}")
        return [f"FAISS search execution failed: {e}"]