from app.rag.retriever import get_retriever , build_or_load_vectorstore
from langchain_core.tools import tool

_vectorstore = build_or_load_vectorstore([])
_retriever = get_retriever(_vectorstore)

@tool
def search_financial_documents(query: str) -> str:
    """
    use this function to retrive the doctument and return its content, it takes query parameter.
    internal documents, annual reports, filings ke liye use karo — web search nahi, official documents se data chahiye ho tab.
    """
    
    
    docs = _retriever.invoke(query)
    content = ""
    for data in docs:
        content+=data.page_content 
        content+="\n"
        content+=str(data.metadata)

    return content


if __name__ == "__main__":
    print(search_financial_documents.invoke(
        {"query": "revenue figures"}
    ))
    print(search_financial_documents.invoke(
        {"query": "revenue figures"}
    ))