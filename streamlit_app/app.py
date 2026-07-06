"""
FinSight — Streamlit frontend entry point.

Run with:
    streamlit run streamlit_app/app.py
(the FastAPI backend must already be running on http://localhost:8000)
"""
import streamlit as st

from components.chat import render_chat
from components.report import render_report
from components.sidebar import render_sidebar

st.set_page_config(
    page_title="FinSight",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- session_state defaults --------------------------------------------------
# This whole file reruns top-to-bottom on every click/keystroke. Local
# variables would be wiped each time, so anything that needs to survive a
# rerun -- which thread we're on, the report text, whether we're mid-stream
# -- lives in st.session_state. The `if key not in st.session_state` guard
# matters: without it, every rerun would reset state back to its default
# and the app would never actually progress past step one.
_DEFAULTS = {
    "thread_id": None,
    "company": "",
    "report": "",
    "sources": [],
    "errors": [],
    "view": "chat",  # "chat" or "report"
    "streaming": False,
    "awaiting_approval": False,
    "agent_steps": [],
    "current_tokens": "",
    "active_thread_id": None,
}
for _key, _val in _DEFAULTS.items():
    if _key not in st.session_state:
        st.session_state[_key] = _val

# --- layout -------------------------------------------------------------------
sidebar_col, main_col = st.columns([1, 3])

with sidebar_col:
    render_sidebar()

with main_col:
    st.title("📊 FinSight — Financial Research Agent")
    st.caption("Multi-agent AI system for financial analysis")

    # A click on a sidebar history item sets active_thread_id + view="report"
    # on the PREVIOUS run, then triggers a rerun. By the time we reach this
    # check, active_thread_id is just another session_state value -- there's
    # no special "history click handler", just this same state-checking
    # pattern as everywhere else. render_report() does the actual fetch.
    if st.session_state["view"] == "report":
        render_report()
    else:
        render_chat()