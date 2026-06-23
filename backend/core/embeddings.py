import chromadb
from sentence_transformers import SentenceTransformer
from typing import List
import os

model = SentenceTransformer('all-MiniLM-L6-v2')

chroma_client = chromadb.PersistentClient(path="./chroma_store")

def get_or_create_collection(document_id: int):
    return chroma_client.get_or_create_collection(
        name=f"document_{document_id}"
    )

def store_chunks(document_id: int, chunks: List[str]):
    collection = get_or_create_collection(document_id)
    
    embeddings = model.encode(chunks).tolist()
    
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    
    collection.add(
        documents=chunks,
        embeddings=embeddings,
        ids=ids
    )
    
    return len(chunks)

def search_chunks(document_id: int, query: str, n_results: int = 5) -> List[str]:
    collection = get_or_create_collection(document_id)
    
    query_embedding = model.encode([query]).tolist()
    
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=n_results
    )
    
    return results['documents'][0]

def delete_collection(document_id: int):
    try:
        chroma_client.delete_collection(name=f"document_{document_id}")
    except:
        pass