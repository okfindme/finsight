from langchain_openai import ChatOpenAI
from pydantic import BaseModel
from app.core.config import settings
from app.prompts.financial import COMPANY_ANALYSIS_PROMPT
from langchain_core.output_parsers import StrOutputParser

def get_llm(max_token=3000):
    model = ChatOpenAI(
        model=settings.MODEL_NAME,
        api_key=settings.OPENAI_API_KEY,
        temperature=0.1,
        max_completion_tokens=max_token
    )

    return model

class CompanyAnalysis (BaseModel):
    company : str 
    key_points : list[str]
    risk_level : str 
    recommendation : str 
    data_sources_used : list[str]


def get_qa_chain():
    llm = get_llm()
    parser = StrOutputParser()
    chain = COMPANY_ANALYSIS_PROMPT | llm | parser
    return chain


def get_structured_chain():
    llm = get_llm()
    chain = COMPANY_ANALYSIS_PROMPT | llm.with_structured_output(CompanyAnalysis)
    return chain