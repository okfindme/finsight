"""
Thin HTTP wrapper around the FinSight FastAPI backend.

Why HTTP and not a direct Python import of `app.main`:
Streamlit re-runs this whole frontend script on every user interaction
(button click, text input, etc). If we imported the FastAPI app object
directly, that import path would re-instantiate the entire backend --
DB engine, FAISS index, LangGraph checkpointer -- on every single rerun,
and the two processes would each think they owned the "real" state.
Going over HTTP keeps them properly separate: FastAPI is the one source
of truth (DB, FAISS, in-flight LangGraph threads), and Streamlit just
asks it for the latest data each time it redraws. It's slower than an
in-process call by a few milliseconds, which is irrelevant here.
"""
import json
from typing import Generator, Optional

import requests
from sseclient import SSEClient

BASE_URL = "http://localhost:8000"


def handle_api_error(response: requests.Response) -> None:
    """Raise a clear, actionable error if the backend didn't return 200/201."""
    if response.status_code not in (200, 201):
        try:
            body = response.json()
        except ValueError:
            body = response.text
        raise RuntimeError(
            f"FinSight API error {response.status_code} on "
            f"{response.request.method} {response.request.url}: {body}"
        )


def start_analysis(company: str, query: str, thread_id: Optional[str] = None) -> str:
    """POST /analysis/start -> returns the thread_id for this analysis."""
    payload = {"company": company, "query": query}
    if thread_id:
        payload["thread_id"] = thread_id
    resp = requests.post(f"{BASE_URL}/analysis/start", json=payload, timeout=30)
    handle_api_error(resp)
    return resp.json()["thread_id"]


def stream_events(thread_id: str) -> Generator[dict, None, None]:
    """
    Open the SSE stream for a running analysis and yield parsed JSON events.

    The backend writes raw SSE framing to the response body, e.g.:
        data: {"type": "step", "agent": "rag_agent"}\n\n
    `sseclient-py` knows how to parse that framing (it watches for the
    `data:` prefix and the blank-line terminator) and hands back `Event`
    objects with a `.data` attribute containing the raw JSON string --
    we just need to `json.loads()` it.
    """
    resp = requests.get(
        f"{BASE_URL}/analysis/stream/{thread_id}", stream=True, timeout=None
    )
    handle_api_error(resp)
    client = SSEClient(resp)
    for msg in client.events():
        if not msg.data:
            continue
        yield json.loads(msg.data)


def get_status(thread_id: str) -> dict:
    """GET /analysis/status/{thread_id}"""
    resp = requests.get(f"{BASE_URL}/analysis/status/{thread_id}", timeout=15)
    handle_api_error(resp)
    return resp.json()


def get_report(thread_id: str) -> dict:
    """GET /analysis/report/{thread_id} -> ReportResponse dict"""
    resp = requests.get(f"{BASE_URL}/analysis/report/{thread_id}", timeout=15)
    handle_api_error(resp)
    return resp.json()


def approve_analysis(thread_id: str, feedback: Optional[str] = None) -> dict:
    """
    POST /analysis/approve/{thread_id} -- resumes the interrupted graph.

    The backend's body parameter is a bare `str | None`, not a Pydantic
    model wrapping it as {"feedback": ...} -- so the request body must be
    the JSON-encoded value itself: literal `null` to approve as-is, or a
    quoted JSON string for revision feedback. We can't use requests'
    `json=` kwarg for this: `json=None` is treated by requests as "send no
    body" rather than a literal null, and `json={"feedback": feedback}`
    sends an object where the backend wants a raw string. Encoding it
    ourselves with `json.dumps` and setting the content-type manually
    avoids both problems.
    """
    resp = requests.post(
        f"{BASE_URL}/analysis/approve/{thread_id}",
        data=json.dumps(feedback),
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    handle_api_error(resp)
    return resp.json()


def get_history() -> list[dict]:
    """GET /analysis/history -> list of HistoryItem dicts"""
    resp = requests.get(f"{BASE_URL}/analysis/history", timeout=15)
    handle_api_error(resp)
    return resp.json()


def upload_document(file_bytes: bytes, filename: str) -> dict:
    """POST /documents/upload (multipart) -> DocumentUploadResponse dict"""
    files = {"file": (filename, file_bytes)}
    resp = requests.post(f"{BASE_URL}/documents/upload", files=files, timeout=60)
    handle_api_error(resp)
    return resp.json()


def list_documents() -> list[dict]:
    """GET /documents/list"""
    resp = requests.get(f"{BASE_URL}/documents/list", timeout=15)
    handle_api_error(resp)
    return resp.json()


def get_health() -> dict:
    """GET /health -> health status dict (db / faiss / llm)"""
    resp = requests.get(f"{BASE_URL}/health", timeout=10)
    handle_api_error(resp)
    return resp.json()