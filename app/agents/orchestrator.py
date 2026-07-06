from app.core.config import settings
from app.chains.qa_chain import get_llm 
from app.agents.state import AgentState
from pydantic import BaseModel , Field
from typing import Literal 
from langchain_core.prompts import PromptTemplate
from langchain.messages import HumanMessage

llm = get_llm()

class Query_intent(BaseModel):
    intent : Literal["risk_analysis", "comparison", "news_sentiment", "general"]

class Company_name(BaseModel):
    company_name : str = Field(..., max_length=100)

async def detect_intent(query:str)->str :

    prompt = PromptTemplate.from_template("""Classify this financial query into exactly one of: 
risk_analysis, comparison, news_sentiment, general.
Return only the category word, nothing else.
Query: {query}""")
    

    chain = prompt |  llm.with_structured_output(Query_intent)
    response = await chain.ainvoke({"query": query})
    
    response  =  str.lower(response.intent)
    result = response
    # if result does not match with any of the required 4 then it gets set to general
    if response not in ["risk_analysis", "comparison", "news_sentiment", "general"] :
        result = "general"

    return result

#print(detect_intent("What are the financial risks for HDFC Bank? Analyze debt levels."))
#print(detect_intent("Compare Infosys and TCS — which has better profit margins?"))
#print(detect_intent("What is the latest news about Reliance Industries this quarter?"))
#print(detect_intent("Give me a comprehensive analysis of Wipro."))

async def orchestrator_node(state: AgentState) -> dict:
    print(">>> ORCHESTRATOR STARTED")
    intent = await detect_intent(state["query"])
    
    # Extract company name from query
    company_prompt = PromptTemplate.from_template(
        "Extract the company name from this query. Return only the company name, nothing else.\nQuery: {query}"
    )
    company_chain = company_prompt |  llm.with_structured_output(Company_name)
    extracted_company  = await company_chain.ainvoke({"query": state["query"]})
    company = extracted_company .company_name.strip()
    if not company:
        company = state.get("company","")
    return {
        "intent": intent,
        "company": company ,
        "current_step": ["orchestrator_complete"]
    }

# ------ testing the async ----------
if __name__ == "__main__":
    import asyncio
    asyncio.run(orchestrator_node({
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

