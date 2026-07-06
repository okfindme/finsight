"""
len function only works with str as for dict it will return the number of keys it has hence if the dic has 1 key it will fail the len(result) < 20 validation- 

-->> in the production environment we will check it like this - 

def _is_valid_result(result) -> bool:
    if result is None:
        return False
    if isinstance(result, str):
        return len(result) >= 20
    if isinstance(result, dict):
        return len(result) > 0
    if isinstance(result, list):
        return len(result) > 0
    return True  # other types — trust them
"""

def with_fallback(primary_fn , fallback_fn , fallback_message : str):
    """
    Wraps a tool call with a two-level fallback.
    
    Level 1: Try primary_fn
    Level 2: If primary fails OR returns empty → try fallback_fn  
    Level 3: If both fail → return fallback_message (never raises)
    
    Args:
        primary_fn: The main function to call
        fallback_fn: Called only if primary fails or returns empty
        fallback_message: Returned if both fail. Use {error} for the exception message.
    """

    def wrapper(*args , **kwargs):
        
        try :
            result =  primary_fn(*args,**kwargs)
            if not result or len(result) < 20 :
                raise  ValueError("primary_fn has Empty or insufficient result")
            
            return result

        except Exception as e :
            try :
                result = fallback_fn(*args , **kwargs)
                if not result or len(result) < 20 :
                    raise  ValueError(" fallback_fn has Empty or insufficient result")
                
                return result
            except Exception :
                return fallback_message.format(error = str(e)) #format() is a string method in Python. It replaces placeholders inside a string with actual values.
    
    return wrapper


import yfinance as yf


# ── yfinance: get_stock_data fallback chain ──────────────────────────────────

def _get_stock_data_primary(ticker: str) -> str:
    """Full yfinance .info — rich but can timeout or rate-limit."""
    info = yf.Ticker(ticker).info
    if not info or len(info) < 5:
        raise ValueError(f"Empty info returned for {ticker}")
    return str(info)


def _get_stock_data_fallback(ticker: str) -> str:
    """Lighter yfinance .fast_info — fewer fields, more reliable."""
    fast = yf.Ticker(ticker).fast_info
    return (
        f"Fast info for {ticker}: "
        f"last_price={fast.get('lastPrice', 'N/A')}, "
        f"market_cap={fast.get('marketCap', 'N/A')}, "
        f"currency={fast.get('currency', 'N/A')}"
    )


get_stock_data_with_fallback = with_fallback(
    primary_fn=_get_stock_data_primary,
    fallback_fn=_get_stock_data_fallback,
    fallback_message="Market data temporarily unavailable for this ticker. Error: {error}"
)


# ── Tavily: financial_news_search fallback chain ─────────────────────────────

def _news_search_primary(ticker: str) -> str:
    """Tavily search — rich articles, but rate-limited (429 after ~100/day)."""
    from app.tools.search_tool import financial_news_search
    result = financial_news_search.invoke({"ticker": ticker})
    return result


def _news_search_fallback(ticker: str) -> str:
    """yfinance .news — no API key, returns recent Yahoo Finance headlines."""
    news = yf.Ticker(ticker).news
    if not news:
        raise ValueError("No news returned from yfinance")
    headlines = [
        f"- {item.get('title', 'No title')} ({item.get('publisher', 'Unknown')})"
        for item in news[:5]
    ]
    return f"Recent headlines for {ticker}:\n" + "\n".join(headlines)


news_search_with_fallback = with_fallback(
    primary_fn=_news_search_primary,
    fallback_fn=_news_search_fallback,
    fallback_message="News unavailable at this time. Analysis will proceed without recent news data. Error: {error}"
)

# -------------------- FAISS Fallback ---------------------------

from app.tools.rag_tool import _retriever , _vectorstore

def format_doc(docs):
    content = ""
    try : 
        if len(docs) == 0:
            return "No documents found"
        for doc in docs :
            content += doc.page_content
            content += "\n -------New page content------ \n"
        return content
    except Exception as e :
        raise ValueError("No documents found")
    
def _rag_search_primary(query:str)-> str :
    docs = _retriever.invoke(query)
    if len(docs) == 0 :
        raise ValueError("doc is empty")
    return format_doc(docs)

def _rag_search_fallback(query:str)-> str :
    docs = _vectorstore.similarity_search(query, k=8)
    if len(docs) == 0 :
        raise ValueError("doc is empty")
    return format_doc(docs)

rag_search_with_fallback = with_fallback(_rag_search_primary ,
                                        _rag_search_fallback ,
                                        fallback_message= "No relevant documents found. Web search data will be used as primary source. Error: {error}")

# ── calculate_financial_ratios ───────────────────────────────────────────────
# No fallback wrapper needed. calculator_tool.py already handles:
# - Missing fields: returns "Cannot calculate ratios. Missing values: ..."
# - ZeroDivisionError: caught explicitly, returns error string
# - Never raises — safe to call directly from analysis_agent