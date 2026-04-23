import json
import os
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document

def init_retriever(json_path="knowledge_base.json"):
    """
    Initializes a BM25 keyword-based retriever from the local JSON knowledge base.
    """
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Warning: {json_path} not found. Returning empty retriever.")
        data = []

    documents = []
    for item in data:
        page_content = f"Title: {item.get('title', '')}\n{item.get('content', '')}"
        metadata = {"category": item.get("category", "")}
        documents.append(Document(page_content=page_content, metadata=metadata))

    if not documents:
        # Fallback empty documents just to not fail init
        documents.append(Document(page_content="No knowledge available.", metadata={}))

    # Use pure local keyword-based retrieval to avoid Google API Embedding 404 constraints
    retriever = BM25Retriever.from_documents(documents)
    retriever.k = 2
    
    return retriever

# We create a singleton instance if desired, or let the tool initialize it.
# To avoid multiple initializations we'll build a factory/singleton.
_retriever = None

def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = init_retriever()
    return _retriever
