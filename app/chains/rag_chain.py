from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from app.prompts.financial import FINANCIAL_QA_PROMPT
from app.rag.retriever import build_or_load_vectorstore, get_retriever 
from app.rag.loader import load_documents, chunk_documents 
from app.core.config import settings 


def format_docs(docs: list) -> str:
    return "\n\n".join(
        doc.page_content + f"\n[Source: {doc.metadata.get('source', 'unknown')}]"
        for doc in docs
    )


def get_rag_chain():

    # 1. initialize LLM
    model = ChatOpenAI(
        model=settings.MODEL_NAME,
        api_key=settings.OPENAI_API_KEY
    )

    # 2. load docs and chunk them
    docs = load_documents("data/sample_docs")
    chunks = chunk_documents(docs)

    # 3. build or load vectorstore
    vectorstore = build_or_load_vectorstore(chunks)

    # 4. get retriever from vectorstore
    retriever = get_retriever(vectorstore)

    # 5. build the chain
    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | FINANCIAL_QA_PROMPT
        | model
        | StrOutputParser()
    )

    return rag_chain

if __name__ == "__main__":
    chain = get_rag_chain()
    
    questions = [
        "What was the revenue growth last year?",
        "What are the key risks mentioned?",
        "What is the debt-to-equity ratio?"
    ]
    
    for question in questions:
        print(f"\n{'='*50}")
        print(f"Q: {question}")
        print(f"A: {chain.invoke(question)}")