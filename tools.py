from langchain_core.tools import tool
from rag import get_retriever

@tool
def search_knowledge_base(query: str) -> str:
    """
    Searches the AutoStream knowledge base for pricing, features, and policies.
    Use this tool whenever the user asks about the product.
    """
    retriever = get_retriever()
    docs = retriever.invoke(query)
    if not docs:
        return "No relevant information found in the knowledge base."
    
    formatted_docs = []
    for d in docs:
        formatted_docs.append(f"[{d.metadata.get('category', 'Info')}] {d.page_content}")
    
    return "\\n\\n".join(formatted_docs)


@tool
def mock_lead_capture(name: str, email: str, platform: str) -> str:
    """
    Captures a high-intent lead. 
    You MUST provide ALL three parameters: name, email, and platform.
    Do NOT call this until you have all three values.
    """
    # Requirements specify we must print this exact format
    print(f"Lead captured successfully: {name}, {email}, {platform}")
    
    return f"Lead saved for {name} ({email}) on {platform}."
