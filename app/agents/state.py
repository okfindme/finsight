from typing import Annotated , TypedDict , Literal
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    messages : Annotated[list[BaseMessage],add_messages] # message history and new messages get appended 
    company : str  # will hold the company name 
    query : str  # what are we searching 
    current_step :Annotated[list[str],operator.add] # it will hold which node was lust run     
    intent : Literal["risk_analysis", "comparison", "news_sentiment", "general"] # detected query type — tells the LLM which analysis path to prioritize.
    
    # ── Agent outputs (each specialist writes to its own field) ──
    rag_results: str | None          # rag_agent writes here
    search_results: str | None       # search_agent writes here
    financial_metrics: dict | None   # analysis_agent writes here
    final_report: str | None         # report_agent writes here

    # ── Critic fields ─────────────────────────────────────
    critic_feedback: str | None      # critic_agent writes its findings here
    revision_needed: bool            # critic sets True = re-run analysis, False = proceed
    revision_count: int              # increments each loop, capped at 2

    # ── Source grounding ──────────────────────────────────
    # every tool result appends a dict here:
    # {"type": "document"/"web", "name": str, "url": str, "date": str, "content_snippet": str}
    sources: Annotated[list[dict],operator.add]

    #-------- ERROR and FALLBACK -----------
    errors : Annotated[list[str] , operator.add]  # Populated when a fallback message string is returned agent detects fallback fired and appends a note
    fallback_used : Annotated[list[str] , operator.add] #Separate from errors so the report agent can distinguish "data missing" vs "fallback degraded data"

    
    # ── Legacy (kept for compatibility) ───────────────────
    analysis_result: str | None
    report_ready: bool
    