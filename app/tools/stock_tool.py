import yfinance as yf
from langchain_core.tools import tool

@tool
def get_stock_data(ticker: str) -> str:
    """
    use the function you wanna find  current price, P/E ratio, market cap, 52-week range, dividend yield. 
    some example of tickers are — INFY, TCS, HDFCBANK, RELIANCE
    """
    ticker = ticker if "." in ticker else ticker + ".NS"
    ticker_info = yf.Ticker(ticker).info
    currentPrice = ticker_info.get("currentPrice") 
    trailingPE = ticker_info.get("trailingPE") 
    marketCap = ticker_info.get("marketCap" )
    fiftyTwoWeekHigh = ticker_info.get("fiftyTwoWeekHigh" )
    fiftyTwoWeekLow = ticker_info.get("fiftyTwoWeekLow") 
    dividendYield = ticker_info.get("dividendYield") 

    return  f'currentPrice = {currentPrice}, trailingPE = {trailingPE}, marketCap = {marketCap}, fiftyTwoWeekHigh = {fiftyTwoWeekHigh}, fiftyTwoWeekLow = {fiftyTwoWeekLow}, dividendYield = {dividendYield}'


@tool
def get_stock_history(ticker: str, period: str) -> str:
    """
    use this function to find the history data with valid period option of - 1mo, 3mo, 6mo, 1y, 2y
    """
    ticker = ticker if "." in ticker else ticker + ".NS"
    hist = yf.Ticker(ticker).history(period=period)

    start_price = hist['Open'].iloc[0]
    end_price = hist['Close'].iloc[-1]
    period_high = hist['High'].max()
    period_low = hist['Low'].min()

    # 3. Calculate % change
    pct_change = ((end_price - start_price) / start_price) * 100

    return f"Start Price: {start_price} End Price: {end_price} Period High: {period_high} Period Low: {period_low} Percent Change: {pct_change:.2f}%"
   


if __name__ == "__main__":
    print(get_stock_data.invoke({"ticker": "INFY"}))
    print("---")
    print(get_stock_history.invoke({"ticker": "INFY", "period": "3mo"}))