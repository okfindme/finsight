from langgraph.prebuilt import ToolNode 
from app.tools.stock_tool import get_stock_data, get_stock_history
from app.tools.search_tool import financial_news_search
from app.tools.calculator_tool import calculate_financial_ratios
from app.tools.rag_tool import search_financial_documents

all_tools = [get_stock_data, get_stock_history ,financial_news_search , calculate_financial_ratios , search_financial_documents]

tool_node = ToolNode(tools=all_tools)