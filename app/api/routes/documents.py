# whole file written by ai need to understand this - i will understand this later on 
from fastapi import APIRouter, UploadFile, File, HTTPException, status, Request
from app.schemas.analysis import DocumentUploadResponse
from app.rag.loader import chunk_documents
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from pathlib import Path
import os

documents_router = APIRouter()

UPLOAD_DIR = "data/uploads"


@documents_router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(request: Request, file: UploadFile = File(...)):
    ext = Path(file.filename).suffix.lower()
    if ext not in (".pdf", ".txt"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf and .txt files are allowed"
        )

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    save_path = os.path.join(UPLOAD_DIR, file.filename)

    contents = await file.read()
    with open(save_path, "wb") as f:
        f.write(contents)

    # Load only this one file, not the whole folder
    if ext == ".pdf":
        loaded_docs = PyPDFLoader(save_path).load()
    else:
        loaded_docs = TextLoader(save_path, encoding="utf-8").load()

    chunks = chunk_documents(loaded_docs)

    vectorstore = request.app.state.vectorstore
    vectorstore.add_documents(chunks)
    vectorstore.save_local("faiss_index")

    return {
        "filename": file.filename,
        "chunk_count": len(chunks),
        "status": "success",
        "message": f"{file.filename} indexed successfully with {len(chunks)} chunks."
    }


@documents_router.get("/list")
async def list_documents(request: Request):
    vectorstore = getattr(request.app.state, "vectorstore", None)
    if vectorstore is None:
        return []

    sources = set()
    for doc in vectorstore.docstore._dict.values():
        source = doc.metadata.get("source")
        if source:
            sources.add(source)

    return [{"filename": s} for s in sources]