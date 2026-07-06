from langgraph.graph import StateGraph , START , END
from app.agents.state import AgentState
from app.agents.orchestrator import orchestrator_node
#-------- using send and Memory saver  -------------
from langgraph.types import Send
from langgraph.checkpoint.memory import MemorySaver
#-------- importing the node functions -------------
from app.agents.analysis_agent import analysis_agent_node
from app.agents.critic_agent import critic_agent_node
from app.agents.report_agent import report_agent_node
from app.agents.search_agent import search_agent_node
from app.agents.rag_agent import rag_agent_node
from langchain_core.messages import HumanMessage


def route_to_parallel_agents(state:AgentState) -> list :
    return [
        Send("rag_agent", state),
        Send("search_agent" , state)
    ]

def route_after_critic(state:AgentState) -> str :
    if state.get("revision_needed",False) and state.get("revision_count",0) < 2 :
        return "analysis_agent"
    else :
        return "report_agent"

builder = StateGraph(AgentState)

# -------- adding nodes ----------
builder.add_node("orchestrator", orchestrator_node)
builder.add_node("analysis_agent", analysis_agent_node)
builder.add_node("critic_agent", critic_agent_node)
builder.add_node("report_agent",report_agent_node)
builder.add_node("search_agent",search_agent_node)
builder.add_node("rag_agent",rag_agent_node)

# ---------- adding the edges ----------
builder.add_edge(START , "orchestrator")
builder.add_conditional_edges("orchestrator",route_to_parallel_agents)
builder.add_edge("rag_agent","analysis_agent")
builder.add_edge("search_agent","analysis_agent")
builder.add_edge("analysis_agent", "critic_agent")
builder.add_conditional_edges("critic_agent" , route_after_critic)
builder.add_edge("report_agent", END)


checkpointer = MemorySaver()
graph = builder.compile(checkpointer=checkpointer , interrupt_before=["report_agent"])
print(graph.get_graph().draw_ascii())




#-------------------------------------- async stream ----------------------------------------
async def stream_analysis(company: str, query: str, thread_id: str):
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    initial_state = {
    "messages": [HumanMessage(content=query)],
    "query": query,
    "company": company,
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
    "errors":[],
    "fallback_used":[],
    "analysis_result": None
}


    specialist_agents = {
        "analysis_agent",
        "critic_agent",
        "rag_agent",
        "report_agent",
        "search_agent",
    }

    async for event in graph.astream_events(
        initial_state,
        config=config,
        version="v2"
    ):
        event_name = event["event"]

        # Stream LLM tokens
        if event_name == "on_chat_model_stream":
            chunk = event.get("data", {}).get("chunk")

            if chunk and getattr(chunk, "content", None):
                yield {
                    "type": "token",
                    "content": chunk.content
                }

        # Tool started
        elif event_name == "on_tool_start":
            yield {
                "type": "tool_call",
                "tool": event["name"],
                "status": "started"
            }

        # Tool completed
        elif event_name == "on_tool_end":
            yield {
                "type": "tool_call",
                "tool": event["name"],
                "status": "complete"
            }

        # Specialist agent started
        elif event_name == "on_chain_start":
            node_name = event["name"]

            if node_name in specialist_agents:
                yield {
                    "type": "step",
                    "agent": node_name,
                    "status": "started"
                }

        # Report finished
        elif event_name == "on_chain_end":
            node_name = event["name"]

            if node_name == "report_agent":
                final_state = graph.get_state(config=config).values
                yield {
                    "type": "complete",
                    "report": final_state.get("final_report"),
                    "sources": final_state.get("sources", []),
                    "errors": final_state.get("errors", [])
                }

    yield {
        "type": "interrupt",
        "message": "Human review required before report generation"
    }