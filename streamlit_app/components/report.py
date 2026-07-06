"""Report viewer: rendered markdown, sources, and download buttons."""
import streamlit as st

from utils.api_client import get_report
from utils.pdf_generator import generate_pdf

_RESET_KEYS = [
    "thread_id", "company", "report", "sources", "errors", "view",
    "streaming", "awaiting_approval", "current_tokens", "agent_steps",
    "active_thread_id",
]


def render_report() -> None:
    _load_active_thread_if_needed()

    if not st.session_state.get("report"):
        st.info("No report loaded yet. Start a new analysis or pick one from history.")
        return

    _render_header()
    _render_errors()

    # The report agent already writes ## headers, **bold**, and lists as
    # markdown -- st.markdown renders that natively, no conversion needed.
    st.markdown(st.session_state["report"])

    _render_sources()
    _render_downloads()
    _render_new_analysis_button()


def _load_active_thread_if_needed() -> None:
    """If a sidebar history item was clicked, fetch that thread's report."""
    active_id = st.session_state.get("active_thread_id")
    if not active_id:
        return
    if st.session_state.get("thread_id") == active_id and st.session_state.get("report"):
        st.session_state["active_thread_id"] = None
        return  # already loaded, nothing to do

    try:
        data = get_report(active_id)
        st.session_state["thread_id"] = active_id
        st.session_state["company"] = data.get("company", "")
        st.session_state["report"] = data.get("report", "")
        st.session_state["sources"] = data.get("sources", [])
        st.session_state["errors"] = data.get("errors", [])
    except Exception as exc:
        st.error(f"Could not load report for that analysis: {exc}")
    finally:
        st.session_state["active_thread_id"] = None


def _render_header() -> None:
    st.subheader(f"📊 {st.session_state.get('company', '')} — Research Report")

    meta_cols = st.columns(3)
    with meta_cols[0]:
        st.caption(f"Sources: {len(st.session_state.get('sources', []))}")
    with meta_cols[1]:
        errors = st.session_state.get("errors", [])
        st.caption(f"Fallbacks used: {len(errors)}")
    with meta_cols[2]:
        st.caption(f"Thread: {str(st.session_state.get('thread_id', ''))[:8]}")


def _render_errors() -> None:
    errors = st.session_state.get("errors", [])
    if not errors:
        return
    st.warning("⚠️ Data Quality Note: some sources were unavailable. See errors below.")
    with st.expander("Data quality details"):
        for err in errors:
            st.write(f"• {err}")


def _render_sources() -> None:
    sources = st.session_state.get("sources", [])
    if not sources:
        return
    st.subheader("📚 Sources")
    for i, src in enumerate(sources, start=1):
        name = src.get("name") or src.get("source_name") or "Unknown source"
        date = src.get("date") or src.get("source_date") or ""
        url = src.get("url")
        line = f"**[{i}]** {name}"
        if date:
            line += f" — {date}"
        if url:
            line += f" — [{url}]({url})"
        st.markdown(line)


def _render_downloads() -> None:
    col1, col2 = st.columns(2)
    company = st.session_state.get("company") or "report"

    with col1:
        st.download_button(
            "📄 Download Markdown",
            data=st.session_state["report"],
            file_name=f"{company}_report.md",
            mime="text/markdown",
        )

    with col2:
        # Built fresh every time this script runs and the button area is
        # reached -- reports are small (a few KB of text), so there's no
        # real cost to regenerating instead of caching.
        pdf_bytes = generate_pdf(
            st.session_state["report"], company, st.session_state.get("sources", [])
        )
        st.download_button(
            "📑 Download PDF",
            data=pdf_bytes,
            file_name=f"{company}_report.pdf",
            mime="application/pdf",
        )


def _render_new_analysis_button() -> None:
    if st.button("🔍 Start New Analysis"):
        for key in _RESET_KEYS:
            st.session_state.pop(key, None)
        st.rerun()