from app.agents.graph import graph
from langchain_core.messages import HumanMessage
import time

query = "Give me a comprehensive analysis of Infosys"

initial_state = {
    "messages": [HumanMessage(content=query)],
    "query": query,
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
}

config = {"configurable": {"thread_id": "test_001"}}

async def main(initial_state, config):

    start = time.time()
    result = await graph.ainvoke(initial_state, config=config)
    current_state =graph.get_state(config=config)

    print(f"\n{current_state.values.get('financial_metrics')}\n")
    print(f"\n{current_state.values.get('critic_feedback')}\n")
    user_prefrence = input("do you wanna continue =  y/n")
    if str.lower(user_prefrence) == "y":
        result = await graph.ainvoke(None, config)
    else :
        user_feedback = input("provide description what's wrong and whats needs to be updated")
        await graph.aupdate_state(config, {"critic_feedback": f"Human: redo this- {user_feedback}",
                                           "revision_needed": True, 
                                           "revision_count": 0})
        result = await graph.ainvoke(None, config)

    end = time.time()

    print(f"\n=== CURRENT STEP: {result.get('current_step')} ===")
    print(f"\n=== INTENT: {result.get('intent')} ===")
    print(f"\n=== COMPANY: {result.get('company')} ===")
    print(f"\n=== RAG RESULTS POPULATED: {result.get('rag_results') is not None} ===")
    print(f"\n=== SEARCH RESULTS POPULATED: {result.get('search_results') is not None} ===")
    print(f"\n=== CRITIC FEEDBACK: {result.get('critic_feedback')} ===")
    print(f"\n=== REVISION NEEDED: {result.get('revision_needed')} ===")
    print(f"\n=== SOURCES COUNT: {len(result.get('sources', []))} ===")
    print(f"\n=== FINAL REPORT ===\n{result.get('final_report')}")
    print(f"\n=== TIME TAKEN: {end - start:.2f}s ===")

#---------- testing it ----------

import asyncio
from app.agents.graph import stream_analysis


async def test_stream():
    async for event in stream_analysis(
        "Infosys",
        "Comprehensive financial analysis",
        "stream_test_1"
    ):
        event_type = event["type"]

        if event_type == "token":
            print(event["content"], end="", flush=True)

        elif event_type == "step":
            print(f"\n[STEP] {event['agent']}")

        elif event_type == "tool_call":
            print(f"[TOOL] {event['tool']} - {event['status']}")

        elif event_type == "complete":
            print(f"\n[COMPLETE]\n{event['final_report'][:300]}")

        elif event_type == "interrupt":
            print(f"\n[INTERRUPT] {event['message']}")
            break


if __name__ == "__main__":
    asyncio.run(test_stream())