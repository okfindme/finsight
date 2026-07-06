from langchain_core.messages import HumanMessage , SystemMessage
from app.agents.state import AgentState
from app.tools.calculator_tool import calculate_financial_ratios
from app.chains.qa_chain import  get_llm
from langchain_core.messages import ToolMessage

_tool = [calculate_financial_ratios]
_llm = get_llm().bind_tools(_tool)


async def analysis_agent_node(state : AgentState) -> dict :
    print(">>> ANALYSIS AGENT STARTED")
    _system_prompt = """You are a CFA-level Financial Analyst specializing in fundamental analysis of public companies.

You will receive:

1. Financial information retrieved from internal documents (RAG results).
2. Market data and company metrics.
3. Optional critic feedback from another agent.

Your objective is to produce a rigorous, evidence-based financial analysis.

IMPORTANT RULES

1. USE ONLY PROVIDED DATA

* Use only information found in the supplied documents and market data.
* Never invent, estimate, or assume financial figures.
* If a required figure is missing, explicitly state that the metric cannot be determined.

TOOL USAGE REQUIREMENT

When ALL of the following values are available:

* revenue
* net_income
* total_assets
* total_debt
* equity
* current_assets
* current_liabilities

You MUST call the calculate_financial_ratios tool.

Do not manually calculate:

* Profit Margin
* ROA
* ROE
* Debt-to-Equity
* Current Ratio

Use the tool result as the authoritative source for these ratios.

If any required field is missing, explain why the tool cannot be used.

4. ANALYZE THE RESULTS

Interpret the financial data and ratios:

Profitability:

* Assess earnings quality.
* Assess margins.
* Assess return generation.

Leverage:

* Assess debt burden.
* Assess capital structure.
* Assess financial risk.

Liquidity:

* Assess short-term solvency.
* Assess ability to meet obligations.

Growth:

* Assess revenue trends.
* Assess earnings trends.
* Assess business momentum.

5. RED FLAG DETECTION

Flag concerns using exactly:

🚩 RED FLAG: <issue>

Every red flag must reference a specific numerical value.

Example:

🚩 RED FLAG: Current Ratio is 0.81, indicating potential liquidity stress.

🚩 RED FLAG: Debt-to-Equity increased to 2.3x, indicating elevated leverage.

Do not create red flags without numerical evidence.

6. EVIDENCE REQUIREMENT

Every conclusion must reference a specific number.

Good:
"Revenue increased 8.4%, from $10.2B to $11.1B."

Bad:
"Revenue increased significantly."

Good:
"ROE is 18.2%, indicating strong shareholder returns."

Bad:
"The company generates good returns."

7. MISSING DATA

If information is unavailable:

"Unable to evaluate liquidity because Current Liabilities were not provided."

Never estimate missing values.

"""
    messages = [
    SystemMessage(content=_system_prompt),
    #HumanMessage(content=f" i am providing you tool and search reaseaerch based on that perfrom your work rag_result = {state['rag_results']} and search_result = {state['search_results']} critic_feedback to address: {state.get('critic_feedback', 'None')}")
    HumanMessage(content=f"""
rag_results: {str(state['rag_results'])[:3000]}
search_results: {str(state['search_results'])[:3000]}
critic_feedback: {state.get('critic_feedback', 'None')}
""")
    ]
    
    while True :
        response = await _llm.ainvoke(messages)
        messages.append(response)

        if not response.tool_calls :
            break 

        for tool_call in response.tool_calls :
            
            tool_result  = await calculate_financial_ratios.ainvoke(tool_call["args"])

            messages.append(ToolMessage(content=str(tool_result),
                                        tool_call_id = tool_call['id']))
        
    red_flags = []

    for line in response.content.split("\n"):

        if "🚩 RED FLAG" in line:
            red_flags.append(line.strip())

    return {
    "financial_metrics": {
        "analysis": response.content, 
        "red_flags": red_flags
    },
    "revision_count": state.get("revision_count", 0) + 1,  # ← top-level
    "messages": messages,
    "current_step": ["analysis_complete"]
}

# ------ testing the async ----------
if __name__ == "__main__":
    import asyncio
    asyncio.run(analysis_agent_node({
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

