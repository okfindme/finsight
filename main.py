from app.chains.qa_chain import get_qa_chain , get_structured_chain 
from app.chains.rag_chain import get_rag_chain

import time

rag_chain = get_rag_chain()
qa_chain = get_qa_chain()

# stream only works with stroutputparser as these output are not validated and does not has any fixed schema
# to use stream on with_structured_output use low_level function .stream_events()
for chunk in qa_chain.stream({
    "company_name":"Infosys",
    "analysis_type":"revenue trends"
}):
    print(chunk, end="", flush=True)

print("\n")

structuer_chain = get_structured_chain()
start = time.time()
result = structuer_chain.invoke({
    "company_name":"Infosys",
    "analysis_type":"revenue trends"
})
end = time.time()
print(result)
print(result.risk_level)
print(result.key_points)
print(f"Latency: {end-start:.2f}s")

start = time.time()
print("--->> running a rag chain <<---")
result = rag_chain.invoke("What was the revenue growth last year?")
end = time.time()
print(result)
print(f"Latency: {end-start:.2f}s")

qa_chain.get_graph().print_ascii()

# ============ PART 3: TOOL CALLING ============
from app.chains.qa_chain import get_llm
from app.tools.stock_tool import get_stock_data, get_stock_history
from app.tools.search_tool import financial_news_search
from app.tools.calculator_tool import calculate_financial_ratios
from app.tools.rag_tool import search_financial_documents

tools = [get_stock_data, get_stock_history,
         financial_news_search,
         calculate_financial_ratios,
         search_financial_documents]

llm_with_tools = get_llm().bind_tools(tools)

query = """What is Infosys's current P/E ratio, what does recent news 
say about them, and what is their profit margin if revenue is 
153670 crore and net income is 26248 crore?"""

response = llm_with_tools.invoke(query)

print("CONTENT:", response.content)
print("TOOL CALLS:", response.tool_calls)

# ============ PART D: MANUALLY EXECUTE TOOL CALLS ============
from langchain_core.messages import ToolMessage, HumanMessage, AIMessage

tool_map = {
    "get_stock_data": get_stock_data,
    "get_stock_history": get_stock_history,
    "financial_news_search": financial_news_search,
    "calculate_financial_ratios": calculate_financial_ratios,
    "search_financial_documents": search_financial_documents
}

tool_messages = []
for tool_call in response.tool_calls:
    tool_name = tool_call["name"]
    tool_args = tool_call["args"]
    result = tool_map[tool_name].invoke(tool_args)
    print(f"\nTool: {tool_name}")
    print(f"Result: {str(result)[:200]}")
    
    # ToolMessage banao har result ke liye
    tool_messages.append(ToolMessage(
        content=str(result),
        tool_call_id=tool_call["id"]
    ))

# ============ PART E: FEED RESULTS BACK TO LLM ============
# Full conversation history bhejo — query + LLM response + tool results
messages = [
    HumanMessage(content=query),
    AIMessage(content="", tool_calls=response.tool_calls),
    *tool_messages
]

final_response = llm_with_tools.invoke(messages)
print("\n\n====== FINAL ANSWER ======")
print(final_response.content)

# ============ PART 4: LANGGRAPH AGENT ============
from app.agents.graph import graph
from langchain_core.messages import HumanMessage, AIMessage

test_queries = [
    {
        "query": "What are the financial risks for HDFC Bank? Analyze debt levels and asset quality.",
        "company": "HDFC Bank"
    },
    #{
    #    "query": "Compare Infosys and TCS — which has better profit margins?",
    #    "company": "Infosys"
    #},
    {
        "query": "What is the latest news about Reliance Industries this quarter?",
        "company": "Reliance"
    },
    {
        "query": "Give me a comprehensive analysis of Wipro.",
        "company": "Wipro"
    }
]

for test in test_queries:
    print(f"\n{'='*60}")
    print(f"QUERY: {test['query']}")
    print('='*60)

    initial_state = {
        "messages": [HumanMessage(content=test["query"])],
        "company": test["company"],
        "query": test["query"],
        "intent": "",
        "analysis_result": None,
        "report_ready": False,
        "current_step": ""
    }

    result = graph.invoke(
    initial_state,
    config={"recursion_limit": 10}
     )

    # Intent
    print(f"INTENT: {result['intent']}")

    # Which tools were called and how many times
    tool_names = []
    for msg in result["messages"]:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_names.append(tc["name"])
    print(f"TOOLS CALLED ({len(tool_names)}): {tool_names}")

    # Final answer — last message
    print(f"FINAL RESPONSE: {result['messages'][-1].content[:300]}")

# ============ PART 4B: STREAMING DEMO ============
print("\n\n====== STREAMING DEMO (node-level) ======")

stream_state = {
    "messages": [HumanMessage(content="Give me a comprehensive analysis of Wipro.")],
    "company": "Wipro",
    "query": "Give me a comprehensive analysis of Wipro.",
    "intent": "",
    "analysis_result": None,
    "report_ready": False,
    "current_step": ""
}

for chunk in graph.stream(stream_state, config={"recursion_limit": 25}):
    node_name = list(chunk.keys())[0]
    print(f"\n--- Node fired: {node_name} ---")
    if "messages" in chunk[node_name]:
        last_msg = chunk[node_name]["messages"][-1]
        print(f"Message type: {type(last_msg).__name__}")
        if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
            print(f"Tool calls: {[tc['name'] for tc in last_msg.tool_calls]}")
        if hasattr(last_msg, "content") and last_msg.content:
            print(f"Content preview: {last_msg.content[:150]}")