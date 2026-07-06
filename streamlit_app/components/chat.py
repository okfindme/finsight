"""Chat tab: analysis input, live agent-step streaming, and approval UI."""
import uuid

import streamlit as st

from utils.api_client import (
    approve_analysis,
    get_report,
    get_status,
    start_analysis,
    stream_events,
)


def render_chat() -> None:
    _render_input_form()

    # These two run as a result of session_state flags set by the button
    # handlers above (or by a previous rerun) -- not from a direct call
    # chain. That's the "no callbacks, just check state" model in practice.
    if st.session_state.get("streaming"):
        _run_stream()

    if st.session_state.get("awaiting_approval"):
        _render_approval_ui()


def _render_input_form() -> None:
    col1, col2 = st.columns([2, 1])
    with col1:
        st.text_input("Company name", key="company_input", placeholder="e.g. Infosys")
    with col2:
        st.text_area(
            "Your question",
            key="query_input",
            height=100,
            placeholder="e.g. Comprehensive financial analysis including risk assessment",
        )

    busy = st.session_state.get("streaming") or st.session_state.get("awaiting_approval")
    if st.button("Analyze", key="analyze_btn", disabled=busy):
        company = st.session_state["company_input"].strip()
        query = st.session_state["query_input"].strip()

        if not company or not query:
            st.error("Please enter both a company name and a question.")
            return

        thread_id = str(uuid.uuid4())
        st.session_state["thread_id"] = thread_id
        st.session_state["company"] = company
        st.session_state["status"] = "starting"
        st.session_state["agent_steps"] = []
        st.session_state["current_tokens"] = ""

        try:
            start_analysis(company, query, thread_id)
            st.session_state["streaming"] = True
        except Exception as exc:
            st.error(f"Could not start analysis: {exc}")
            return

        # Setting "streaming" alone wouldn't redraw anything -- the script
        # has already passed the point where it checks that flag this run.
        # st.rerun() restarts the script immediately so the check at the
        # top of render_chat() sees streaming=True on this same click.
        st.rerun()


def _run_stream() -> None:
    thread_id = st.session_state["thread_id"]

    # Each st.empty() reserves one fixed slot in the page. Calling
    # .markdown() / .info() on the SAME placeholder repeatedly overwrites
    # that slot in place. If we used plain st.markdown(...) instead, every
    # token would add a brand new line and the page would scroll forever.
    status_placeholder = st.empty()
    agent_steps_placeholder = st.empty()
    token_placeholder = st.empty()

    try:
        for event in stream_events(thread_id):
            event_type = event.get("type")

            if event_type == "step":
                st.session_state["agent_steps"].append(event)
                steps_text = "\n\n".join(
                    f"🔍 {e.get('agent', 'agent')} running..."
                    for e in st.session_state["agent_steps"]
                )
                agent_steps_placeholder.info(steps_text)

            elif event_type == "token":
                st.session_state["current_tokens"] += event.get("content", "")
                token_placeholder.markdown(st.session_state["current_tokens"])

            elif event_type == "tool_call":
                status_placeholder.caption(
                    f"🔧 {event.get('tool', 'tool')} — {event.get('status', '')}"
                )

            elif event_type == "interrupt":
                st.session_state["awaiting_approval"] = True
                st.session_state["streaming"] = False
                break

            elif event_type == "complete":
                st.session_state["report"] = event.get("report", "")
                st.session_state["sources"] = event.get("sources", [])
                st.session_state["errors"] = event.get("errors", [])
                st.session_state["streaming"] = False
                st.session_state["view"] = "report"
                break

            elif event_type == "error":
                st.session_state["streaming"] = False
                st.error(f"Analysis failed: {event.get('message', 'unknown error')}")
                return

    except Exception as exc:
        st.session_state["streaming"] = False
        st.error(f"Lost connection to analysis stream: {exc}")
        return

    # The stream ended (interrupt, complete, or error) -- rerun so the
    # script reflects whatever flags we just changed: either the approval
    # UI appears, or render_report() takes over.
    st.rerun()


def _render_approval_ui() -> None:
    st.warning("⚠️ Agent analysis complete. Review before generating final report.")

    with st.expander("Review analysis results", expanded=True):
        try:
            # get_report() reads the same row approve_analysis() writes to
            # on completion -- before approval, that row isn't "complete"
            # yet, so get_status() is the call that actually has something
            # to show at this point (intermediate state, not final_report).
            summary = get_status(st.session_state["thread_id"])
            st.json(summary)
        except Exception as exc:
            st.caption(f"Could not load analysis summary: {exc}")

    feedback = st.text_area(
        "Optional feedback for revision (leave blank to approve as-is)",
        key="approval_feedback",
    )

    col1, col2 = st.columns(2)
    with col1:
        approve_clicked = st.button("✅ Approve Report", key="approve_btn")
    with col2:
        revise_clicked = st.button("🔄 Request Revision", key="revise_btn")

    if approve_clicked:
        _submit_approval(feedback=None)
    elif revise_clicked:
        _submit_approval(feedback=feedback.strip() or None)


def _submit_approval(feedback) -> None:
    """
    Architectural note: on the backend, approve_analysis() resumes the
    interrupted graph with `ainvoke` (a direct call, not a generator) and
    gets the final state back as a plain return value -- it writes
    status="complete", final_report, sources, errors, and completed_at to
    the DB *inside that same request*, before responding to us.

    The original SSE stream (run_analysis()'s `async for` loop) already
    exited the moment it yielded the "interrupt" event. Nothing re-opens
    it on resume, so there is no second stream for this function to
    consume. By the time approve_analysis() returns here, the completed
    report already exists in the DB -- we just need to read it, either
    from the response body directly or, if the endpoint only returns a
    slim ack, via get_report().
    """
    try:
        result = approve_analysis(st.session_state["thread_id"], feedback)
    except Exception as exc:
        st.error(f"Could not submit approval: {exc}")
        return

    st.session_state["awaiting_approval"] = False
    st.session_state["streaming"] = False  # nothing left to stream

    # Defensive: if a "Request Revision" can send the graph back into
    # another review cycle rather than straight to completion, the
    # approve response should say so. Adjust this status string to match
    # whatever your backend actually returns for that case.
    status = str(result.get("status", "complete")).lower()
    if status in ("interrupted", "awaiting_approval", "pending_approval"):
        st.session_state["awaiting_approval"] = True
        st.rerun()
        return

    report = result.get("report") or result.get("final_report")
    if report:
        st.session_state["report"] = report
        st.session_state["sources"] = result.get("sources", [])
        st.session_state["errors"] = result.get("errors", [])
    else:
        # approve_analysis() may return a slim ack rather than the full
        # report payload -- fall back to reading the same DB row we just
        # wrote, via the report endpoint.
        try:
            data = get_report(st.session_state["thread_id"])
            st.session_state["report"] = data.get("report", "")
            st.session_state["sources"] = data.get("sources", [])
            st.session_state["errors"] = data.get("errors", [])
        except Exception as exc:
            st.error(f"Approval succeeded but could not load the report: {exc}")
            return

    st.session_state["view"] = "report"
    st.rerun()