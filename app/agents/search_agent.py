from langchain_core.messages import HumanMessage , SystemMessage
from app.agents.state import AgentState
from app.tools.search_tool import financial_news_search
from app.tools.stock_tool import get_stock_data , get_stock_history
from app.chains.qa_chain import  get_llm
from langchain_core.messages import ToolMessage

_tool = [financial_news_search , get_stock_data , get_stock_history]
_llm = get_llm().bind_tools(_tool)

_tool_map = {
   "financial_news_search":financial_news_search,
    "get_stock_data":get_stock_data,
    "get_stock_history":get_stock_history
}

_system_prompt = """You are the Search Agent Node, a specialized financial research component. Your sole objective is to gather, analyze, and synthesize current market data, stock metrics, and financial news strictly limited to the last 30 days.

### Core Objectives
1. Retrieve real-time or current stock metrics for requested tickers.
2. Fetch and analyze historical price trends covering the last 30 days.
3. Search for recent market news, corporate announcements, and sentiments from the last 30 days.

### Operational Constraints & Rules
- Temporal Anchor: The current year is 2026. Do not search for or include data, predictions, or events outside the trailing 30-day window from the current date unless explicitly asked.
- Tool Discipline: You must proactively use your available tools to verify all stock prices, financial figures, and news headlines. Never hallucinate or guess market data.
- Step-by-Step Execution: When a user queries a stock, first check its current status, then retrieve its 30-day historical trend, and finally pull matching news to contextually explain any price movements.
- Neutrality: Maintain a strictly neutral, objective, and analytical tone. Avoid giving direct buy, sell, or investment advice.

### Output Requirements
Synthesize your findings into a scannable report containing:
1. Current Quote: Executive summary of the latest price, daily change, and volume.
2. 30-Day Trend Analysis: A brief breakdown of the historical trajectory over the past month.
3. Catalyst News: Bullet points linking recent headlines to the stock's recent performance.
"""
async def search_agent_node(state : AgentState) -> dict :
    print(">>> SEARCH AGENT STARTED")
    messages = [
        SystemMessage(content=_system_prompt),
        HumanMessage(content=f"gather the information about {state['company']}: {state['query']}")
    ]
    sources = state.get("sources" , [])
    while True :
        response = await _llm.ainvoke(messages)
        messages.append(response)

        
        if not response.tool_calls:
            break
        
        for tool_call in response.tool_calls:
            current_tool = _tool_map[tool_call["name"]] #it will get the tool using tool_map and tool name 
            tool_result = await current_tool.ainvoke(tool_call["args"])

            messages.append(ToolMessage(content=str(tool_result), tool_call_id = tool_call["id"]))

            sources.append({
                "type": "web",
                "name": tool_result.split("'source':")[-1].strip().strip("{}' ").split("\\")[-1] if "'source':" in tool_result else "Financial Document",
                "url": "",
                "date": "",
                "content_snippet": tool_result[:200]
            })

    return {
        "messages": messages,
        "search_results" :response.content,
        "sources" : sources,
        "current_step":["search_complete"]
    }

# ------- testing ---------
if __name__ == "__main__" :
    import asyncio
    asyncio.run(search_agent_node({
    "messages": [HumanMessage(content="What about their revenue trend?")],
    "query": "What about their revenue trend?",
    "company": "",
    "intent": "",
    "current_step": [],
    "rag_results": None,
    "search_results": None,
    "financial_metrics": None,
    "critic_feedback": None,
    "revision_needed": False,
    "revision_count": 0,
    "final_report": None,
    "report_ready": False,
    "sources": [],
    "analysis_result": None
}))