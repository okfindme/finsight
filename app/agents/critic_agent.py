from langchain_core.messages import HumanMessage , SystemMessage
from app.agents.state import AgentState
from app.chains.qa_chain import  get_llm
from pydantic import BaseModel 
from typing import Literal

_llm = get_llm()

class Critics_analysis (BaseModel):
    critics : str 
    revision_needed : Literal["REVISION_NEEDED","APPROVED"]



async def critic_agent_node ( state : AgentState) -> dict :
    print(">>> CRITIC AGENT STARTED")
    _system_prompt = """
You are a Financial Analysis Reviewer.

Review the analyst's report for:

* Unverified numbers not backed by sources.
* Inconsistencies between metrics, calculations, or conclusions.
* Stale data older than 90 days when freshness matters.
* Missing critical financial metrics required for the analysis.

Provide concise, actionable feedback. Reference the specific issue and explain why it is problematic.

Output format:

## Issues Found

* <issue>
* <issue>

## Recommendations

* <recommendation>
* <recommendation>

End with exactly one of:

VERDICT: REVISION_NEEDED

or

VERDICT: APPROVED

"""
    _human_prompt = f"""
based on this perform your critics analysis and provide your critics analysis and if revision is needed or not  
rag_result ={state["rag_results"]} , 
search_results = {state["search_results"]} , 
financial_metrics based on rag and search ={state["financial_metrics"]}

"""
    messages = [
        SystemMessage(content=_system_prompt), 
        HumanMessage(content=_human_prompt)
    ]

    response = await _llm.with_structured_output(Critics_analysis).ainvoke(messages)
    
    return {
        "messages" : messages,
        "critic_feedback" : response.critics, 
        "revision_needed" :  response.revision_needed == "REVISION_NEEDED",
        "current_step" :["critics_complete"]
    }

#------------- running the async critic ------------------
if __name__ == "__main__":
    import asyncio
    asyncio.run(critic_agent_node({
        "rag_results": "test",
        "search_results": "test",
        "financial_metrics": {}
    }))