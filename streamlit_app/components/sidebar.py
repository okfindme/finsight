"""Sidebar: API health, recent analysis history, and document upload."""
import streamlit as st

from utils.api_client import get_health, get_history, list_documents, upload_document

_STATUS_BADGE = {
    "complete": "✅",
    "completed": "✅",
    "pending": "⏳",
    "running": "⏳",
    "error": "❌",
    "failed": "❌",
}


def render_sidebar() -> None:
    st.subheader("⚙️ System Status")
    _render_health()

    st.divider()
    st.subheader("🕘 Recent Analyses")
    _render_history()

    st.divider()
    st.subheader("📁 Documents")
    _render_upload()


def _render_health() -> None:
    try:
        health = get_health()
    except Exception as exc:
        st.error(f"Could not reach FinSight API: {exc}")
        return

    # Real shape: {"status": "healthy", "db_connected": true,
    #              "faiss_loaded": true, "llm_configured": true,
    #              "timestamp": "..."} -- these are plain booleans, not
    # status strings, so each check is just "is this True".
    checks = {
        "Database": health.get("db_connected", False),
        "FAISS index": health.get("faiss_loaded", False),
        "LLM": health.get("llm_configured", False),
    }

    any_degraded = False
    for label, healthy in checks.items():
        dot = "🟢" if healthy else "🔴"
        if not healthy:
            any_degraded = True
        st.caption(f"{dot} {label}: {'ok' if healthy else 'down'}")

    overall_healthy = str(health.get("status", "")).lower() in ("healthy", "ok")
    if any_degraded or not overall_healthy:
        st.warning("System degraded")


def _render_history() -> None:
    try:
        history = get_history()
    except Exception as exc:
        st.error(f"Could not load history: {exc}")
        return

    if not history:
        st.caption("No analyses yet.")
        return

    for item in history[:10]:
        thread_id = item.get("thread_id")
        company = item.get("company", "Unknown")
        query = item.get("query", "")
        status = item.get("status", "pending")
        badge = _STATUS_BADGE.get(str(status).lower(), "•")

        truncated_query = query if len(query) <= 40 else query[:37] + "..."
        label = f"{badge} {company} — {truncated_query}"

        # key=thread_id keeps every history button unique across reruns --
        # without a unique key, Streamlit can't tell two buttons apart and
        # raises a "duplicate widget" error.
        if st.button(label, key=f"history_{thread_id}", use_container_width=True):
            st.session_state["active_thread_id"] = thread_id
            st.session_state["view"] = "report"


def _render_upload() -> None:
    uploaded = st.file_uploader(
        "Upload financial document", type=["pdf", "txt"], key="doc_uploader"
    )

    if uploaded is not None:
        # st.file_uploader keeps returning the same file across reruns until
        # the user clears it, so without a guard we'd re-upload (and
        # re-index) the same file on every unrelated interaction.
        upload_marker = f"_uploaded_{uploaded.name}_{uploaded.size}"
        if not st.session_state.get(upload_marker):
            try:
                result = upload_document(uploaded.getvalue(), uploaded.name)
                chunk_count = result.get("chunk_count", "?")
                st.success(f"Indexed {chunk_count} chunks")
                st.session_state[upload_marker] = True
            except Exception as exc:
                st.error(f"Upload failed: {exc}")

    try:
        docs = list_documents()
        if docs:
            st.caption("Indexed documents:")
            for doc in docs:
                st.caption(f"• {doc.get('filename', doc.get('name', 'document'))}")
    except Exception as exc:
        st.caption(f"Could not load document list: {exc}")