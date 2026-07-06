from langchain_core.tools import tool
from app.core.config import settings
from langchain_tavily import TavilySearch
import os

os.environ["TAVILY_API_KEY"] = settings.tavily_api_key

tavily = TavilySearch(
    max_results=1,
    topic="finance")

@tool
def financial_news_search(query: str) -> str:
    """
    use this funcition for recent news, earnings reports, analyst ratings, last 30 days ki info. query parameter is the news title u need to search for.
    """
    result = tavily.invoke({"query": query})

    data = ""

    for item in result['results']:
        data += (
            f"Title: {item['title']}\n"
            f"URL: {item['url']}\n"
            f"Content: {item['content']}\n"
            f"---\n\n"
        )
    
    return data 

    
if __name__ == "__main__":
    print(financial_news_search.invoke({"query":"TCS stock price"}))
    print("---")
   