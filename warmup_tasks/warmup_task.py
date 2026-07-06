# warmup2.py
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Load
docs = TextLoader("data/sample_docs/sample_financials.txt", encoding="utf-8").load()

# Inspect raw document
print(f"Type: {type(docs)}")
print(f"Type of first element: {type(docs[0])}")
print(f"page_content preview: {docs[0].page_content[:100]}")
print(f"metadata: {docs[0].metadata}")

# Chunk
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = splitter.split_documents(docs)

print(f"\nTotal chunks: {len(chunks)}")
print(f"Type of chunk: {type(chunks[0])}")
print(f"\nChunk 1 content:\n{chunks[0].page_content}")
print(f"\nChunk 2 content:\n{chunks[1].page_content}")

# Find the overlap
print("\n--- OVERLAP DEMO ---")
print(f"Last 200 chars of chunk 1:\n{chunks[0].page_content[-200:]}")
print(f"First 200 chars of chunk 2:\n{chunks[1].page_content[:200]}")