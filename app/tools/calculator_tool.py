from langchain_core.tools import tool
from typing import Optional
@tool
def calculate_financial_ratios(
    revenue: Optional[float] = None,
    net_income: Optional[float] = None,
    total_assets: Optional[float] = None,
    total_debt: Optional[float] = None,
    equity: Optional[float] = None,
    current_assets: Optional[float] = None,
    current_liabilities: Optional[float] = None
) -> str:
    """
    only use this tool when all parameters are available .
    use this function when you wanna calcualte the financial ratio , currency unit should be same for every variable 
    if unit is not same , convert it to same unit and then calculate
    inputs for this functions are - 
    revenue: float,
    net_income: float,
    total_assets: float,
    total_debt: float,
    equity: float,
    current_assets: float,
    current_liabilities: float
    """
    missing = [name for name, val in {
    "revenue": revenue, "net_income": net_income,
    "total_assets": total_assets, "total_debt": total_debt,
    "equity": equity, "current_assets": current_assets,
    "current_liabilities": current_liabilities
    }.items() if val is None]

    if missing:
        return f"Cannot calculate ratios. Missing values: {', '.join(missing)}"
    try :
        profit_margin = net_income / revenue * 100
        roa = net_income / total_assets * 100
        roe = net_income / equity * 100
        debt_to_equity = total_debt / equity
        current_ratio = current_assets / current_liabilities

        return f"Profit Margin: {profit_margin:.2f}% — higher is better, IT firms typically 15-25%\nROA: {roa:.2f}% — how efficiently assets generate profit\nROE: {roe:.2f}% — return generated on shareholders equity\nDebt/Equity: {debt_to_equity:.2f} — below 1.0 is generally healthy, banks are exception\nCurrent Ratio: {current_ratio:.2f} — above 1.5 means comfortable liquidity\n\n\n\nNote: Interpretation varies by sector — banks typically carry higher D/E than IT firms"
    
    except ZeroDivisionError:
        return "Error: Division by zero — check that equity, revenue, total_assets, current_liabilities are non-zero"
    

if __name__ == "__main__":
    print(calculate_financial_ratios.invoke({
        "revenue": 153670,
        "net_income": 26248,
        "total_assets": 91094,
        "total_debt": 3655,
        "equity": 61226,
        "current_assets": 52919,
        "current_liabilities": 27057
    }))