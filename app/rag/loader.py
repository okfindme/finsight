from langchain_community.document_loaders import TextLoader , PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter 
from pathlib import Path
import glob

def load_documents(folder_path : str )->list :
    doc = []

#Glob (short for global) is a built-in Python module used to find files and folders that match a specific pattern
    for filepath in glob.glob(f"{folder_path}/*.txt"):
        ##with open(filepath,'r',encoding='utf-8') as file:
        text_content = TextLoader(filepath ,encoding="utf-8").load()
        doc.extend(text_content)

    for filepath in glob.glob(f"{folder_path}/*.pdf"):
        text_content = PyPDFLoader(filepath, encoding="utf-8").load()
        doc.extend(text_content)

    return doc

def chunk_documents(docs:list)->list :
    splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,       # Maximum characters per chunk
    chunk_overlap=200)

    chunks = splitter.split_documents(docs)
    return chunks


if __name__ == "__main__":
    docs = load_documents("A:\FINAL_CODING_FILE\PROJECT\\finsight\data\sample_docs")
    
    # Print first doc's content preview and metadata
    print("=== RAW DOCUMENT ===")
    print(len(docs)) # number of list in the docs ( shows how many documents are there )
    print(docs[0].page_content[:200])
    print(docs[0].metadata)
    
    # Chunk
    chunks = chunk_documents(docs)
    
    # Print chunk stats
    print(f"\n=== CHUNKS ===")
    print(f"Total chunks: {len(chunks)}")
    
    for i, chunk in enumerate(chunks[:3]):
        print(f"\n--- Chunk {i+1} ---")
        print(chunk.page_content)
        print(chunk.metadata)
