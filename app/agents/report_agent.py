from langchain_core.messages import HumanMessage , SystemMessage
from app.agents.state import AgentState
from app.chains.qa_chain import  get_llm

from pydantic import BaseModel , Field
from typing import Literal , Annotated 

_llm = get_llm()

class Report_response(BaseModel):
    report_ready : bool
    analysis_result : Annotated[str , Field(...,description="provide the analysis descriptive analysis report based on provided data")]


async def report_agent_node(state : AgentState) -> dict:
    print(">>> REPORT AGENT STARTED")
    _system_message = """You are an Investment Research Writer.

Using the analyst report, source documents, market data, and critic feedback, produce a professional investment research note.

Requirements:

* Write in clear, structured markdown.
* Use exactly these sections:

## Executive Summary

## Financial Health

## Market Position

## Key Risks

## Verdict

## Sources

* Every specific number, percentage, ratio, valuation metric, or financial figure must include a citation in the format [Source N].
* Do not include any figure that cannot be traced to a source.
* Use only the provided information; do not invent facts or estimates.
* Keep conclusions consistent with the analyst findings.
* If critic feedback is provided, explicitly address every issue before finalizing the report.
* If a critic-identified issue cannot be resolved, clearly state the limitation in the relevant section.

Sources section format:

## Sources

[Source 1] <document name>
[Source 2] <document name>
[Source 3] <document name>

Produce only the final research note.
"""
    _human_message = f"""
RAG RESULTS
-----------
{str(state.get("rag_results", ""))[:2000]}

MARKET DATA / SEARCH RESULTS
----------------------------
{str(state.get("search_results", ""))[:2000]}

FINANCIAL METRICS
-----------------
{str(state.get("financial_metrics", ""))[:2000]}

CRITIC FEEDBACK
---------------
{str(state.get("critic_feedback", "No critic feedback provided."))}

SOURCES
-------
{str(state.get("sources", ""))}

Instructions:
- Generate the final investment research note.
- Use only the information provided above.
- Ensure every numerical claim includes a [Source N] citation.
- Address all critic feedback explicitly before finalizing.
"""

    messages = [
        SystemMessage(content= _system_message),
        HumanMessage(content= _human_message) , 
    ]

    response =await _llm.with_structured_output(Report_response).ainvoke(messages)
    
    return {
        "final_report":response.analysis_result,
        "report_ready":response.report_ready,
        "current_step" :["report_complete"]
    }

# --------------------- testing ------------------
if __name__ == "__main__":
    import asyncio
    asyncio.run(report_agent_node({
        "rag_results": "test", "search_results": "test",
        "financial_metrics": {}, "critic_feedback": None,
        "sources": []
    }))