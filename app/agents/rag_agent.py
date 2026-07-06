from langchain_core.messages import HumanMessage , SystemMessage
from app.agents.state import AgentState
from app.tools.rag_tool import search_financial_documents
from app.chains.qa_chain import  get_llm
from langchain_core.messages import ToolMessage

_tools = [search_financial_documents]
_llm = get_llm().bind_tools(_tools)


_SYSTEM_PROMPT = """You are a document research specialist.
Search internal financial documents and annual reports for historical data, 
exact figures, and official statements.
For every piece of data you find, note the source document name.
Do not use web search — only search internal documents."""


async def rag_agent_node(state: AgentState) -> dict:
    print(">>> RAG AGENT STARTED")
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=f"research this for {state['company']}: {state['query']}")
    ]

    sources = state.get("sources",[])
    # ReAct_loop - keep calling tools untils llm stops 
    while True :
        response = await _llm.ainvoke(messages)
        messages.append(response)

        if not response.tool_calls:
            break

        for tool in response.tool_calls:
            tool_result = await search_financial_documents.ainvoke(tool["args"])
            messages.append(ToolMessage(content=str(tool_result) , tool_call_id=tool["id"]))
            # Extract actual source name from tool result metadata
            sources.append({
                "type": "document",
                "name": tool_result.split("'source':")[-1].strip().strip("{}' ").split("\\")[-1] if "'source':" in tool_result else "Financial Document",
                "url": "",
                "date": "",
                "content_snippet": tool_result[:200]
            })
        
        #print("\n=== TOOL CALLS ===")
        #print(response.tool_calls)

    return {"messages": messages,
            "rag_results" :response.content,
            "sources" : sources,
            "current_step":["rag_complete"]}


# =========================
# Run this file directly
# =========================
if __name__ == "__main__":

    import asyncio
    asyncio.run(rag_agent_node({
        "company": "Tesla",
        "query": "What was the revenue growth in 2023?"
    }))
   