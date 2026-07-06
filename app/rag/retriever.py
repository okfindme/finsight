from langchain_community.vectorstores import FAISS
from app.rag.embeddings import get_embedding_model
from app.rag.loader import load_documents , chunk_documents
import os 

def build_or_load_vectorstore(chunks: list, index_path: str = "faiss_index"):
    model = get_embedding_model()
    if os.path.exists("faiss_index"):
        print("----->>> loaded from disk <<<------")
        vectorstore = FAISS.load_local(
            "faiss_index",
            model,
            allow_dangerous_deserialization=True
        )
    else :
        print("----->>> not available in disk <<<------")
        vectorstore = FAISS.from_documents(chunks,model)
        vectorstore.save_local("faiss_index")

    return vectorstore


def get_retriever(vectorstore):
    retrieved_data = vectorstore.as_retriever(
    search_type="similarity", # what type of search we wanna do 
    search_kwargs={"k": 4} # gives no of top similar search 
    )

    return retrieved_data

if __name__ == "__main__":

    doc = load_documents("A:\FINAL_CODING_FILE\PROJECT\\finsight\data\sample_docs")
    print(f"Docs loaded: {len(doc)}")
    chunk = chunk_documents(doc)
    print(f"Chunks created: {len(chunk)}")
    vectorstore = build_or_load_vectorstore(chunk)
    data = get_retriever(vectorstore)

    print("------>> retrived data <<-------")
    print(data)
    results = data.invoke("revenue growth")
    for i, doc in enumerate(results):
        print(f"\n--- Result {i+1} ---")
        print(doc.page_content)
        print(doc.metadata)