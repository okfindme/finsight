#whole code written by ai - need to learn this ( phase 3 - part 1 )
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from alembic.config import Config
from alembic import command
from app.rag.retriever import build_or_load_vectorstore
from app.rag.loader import load_documents, chunk_documents
from app.api.routes.analysis import analysis_router
from app.api.routes.documents import documents_router
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from sqlalchemy import text
import datetime


@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP
    print("FinSight API starting up...")

    # Run migrations
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")

    # Load or build FAISS index
    docs = load_documents("data/sample_docs")
    chunks = chunk_documents(docs)
    app.state.vectorstore = build_or_load_vectorstore(chunks, "faiss_index")

    print("FinSight API started. FAISS index loaded.")

    yield

    # SHUTDOWN
    app.state.vectorstore.save_local("faiss_index")
    print("FinSight API shutting down.")


app = FastAPI(title="FinSight API", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request, call_next):
    start = datetime.datetime.now(datetime.timezone.utc)
    response = await call_next(request)
    latency = (datetime.datetime.now(datetime.timezone.utc) - start).total_seconds() * 1000
    print(f"{request.method} {request.url.path} → {response.status_code} ({latency:.1f}ms)")
    return response


# Routers
app.include_router(analysis_router, prefix="/analysis", tags=["analysis"])
app.include_router(documents_router, prefix="/documents", tags=["documents"])


# Health check
@app.get("/health")
async def health_check():
    # Check DB
    db_connected = False
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            db_connected = True
    except Exception:
        pass

    # Check FAISS
    faiss_loaded = getattr(app.state, "vectorstore", None) is not None

    # Check LLM
    llm_configured = bool(settings.OPENAI_API_KEY)

    all_healthy = db_connected and faiss_loaded and llm_configured

    return {
        "status": "healthy" if all_healthy else "degraded",
        "db_connected": db_connected,
        "faiss_loaded": faiss_loaded,
        "llm_configured": llm_configured,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }