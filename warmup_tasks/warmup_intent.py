from app.core.config import settings
from app.chains.qa_chain import get_llm 
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

def classify_topic(text:str)->str :

    prompt = PromptTemplate.from_template("""Classify this text into exactly one of: tech, sports, politics.
    Return only the category word, nothing else.
    Text: {text}""")

    parser = StrOutputParser()

    llm = get_llm()

    chain = prompt | llm | parser
    result = chain.invoke({"text": text})
    return result

print(classify_topic("The new iPhone was just announced"))