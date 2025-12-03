import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import List, Optional
import pandas as pd
import numpy as np
import yahoo_fin.stock_info as si
from yahooquery import Ticker
import warnings
import math

warnings.filterwarnings("ignore")
load_dotenv()

from features.chunk_embedd import generate_answer, query_chromadb

class QueryRequest(BaseModel):
    query: str
    model_type: Optional[str] = "openai"  # "openai" or "flan"
    model_name: Optional[str] = "gpt-4o-mini"  # specific model name

class StockListRequest(BaseModel):
    tickers: List[str]

app = FastAPI()

# Default Dow Jones stocks
DEFAULT_STOCKS = ['AAPL', 'AMGN', 'AMZN', 'AXP', 'BA', 'CAT', 'CRM', 'CSCO', 'CVX', 
                  'DIS', 'GS', 'HD', 'HON', 'IBM', 'JNJ', 'JPM', 'KO', 'MCD', 'MMM', 
                  'MRK', 'MSFT', 'NKE', 'NVDA', 'PG', 'SHW', 'TRV', 'UNH', 'V', 'VZ', 'WMT']

def clean_value(value):
    """Convert inf/-inf/nan to None for JSON compatibility"""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        if math.isnan(value) or math.isinf(value):
            return None
    return value

@app.get("/")
def read_root():
    return {"message": "Peter Lynch Chatbot API is running."}

@app.get("/dow_jones_stocks")
def get_dow_jones_stocks():
    """Get the default Dow Jones stock list"""
    try:
        stocks = si.tickers_dow()
        return {"stocks": stocks, "count": len(stocks)}
    except Exception as e:
        return {"stocks": DEFAULT_STOCKS, "count": len(DEFAULT_STOCKS)}

@app.post("/financial_data")
def get_financial_data(request: StockListRequest):
    """
    Get LIVE financial data from Yahoo Finance API
    Returns EXACT metrics from notebook with real-time values
    """
    try:
        tickers = request.tickers
        if not tickers:
            raise HTTPException(status_code=400, detail="No tickers provided")
        
        print(f"📊 Fetching LIVE data for {len(tickers)} stocks from Yahoo Finance...")
        
        # LIVE DATA: Fetch from yahooquery API (real-time Yahoo Finance data)
        ticker_obj = Ticker(tickers, asynchronous=True)
        
        # Get multiple data sources for comprehensive metrics
        summary_detail = ticker_obj.summary_detail  # Live price, cash, debt, ratios
        key_stats = ticker_obj.key_stats              # Live financial stats
        financial_data = ticker_obj.financial_data    # Live financial statements
        
        # Combine all data sources
        fin_data_df = pd.DataFrame(summary_detail)
        
        try:
            key_stats_df = pd.DataFrame(key_stats)
            fin_data_df = pd.concat([fin_data_df, key_stats_df])
        except:
            pass
        
        try:
            financial_data_df = pd.DataFrame(financial_data)
            fin_data_df = pd.concat([fin_data_df, financial_data_df])
        except:
            pass
        
        # Remove duplicate indices
        fin_data_df = fin_data_df[~fin_data_df.index.duplicated(keep='first')]
        
        # EXACT metrics from notebook (in exact order)
        notebook_metrics = [
            'maxAge',                      # Data freshness
            'currentPrice',                # LIVE current stock price
            'targetHighPrice',             # LIVE analyst target high
            'targetLowPrice',              # LIVE analyst target low
            'targetMeanPrice',             # LIVE analyst target mean
            'targetMedianPrice',           # LIVE analyst target median
            'recommendationMean',          # LIVE analyst recommendation
            'recommendationKey',           # LIVE recommendation (buy/sell/hold)
            'numberOfAnalystOpinions',     # LIVE analyst count
            'totalCash',                   # LIVE total cash
            'totalCashPerShare',           # LIVE cash per share
            'ebitda',                      # LIVE EBITDA
            'totalDebt',                   # LIVE total debt
            'quickRatio',                  # LIVE quick ratio
            'currentRatio',                # LIVE current ratio
            'totalRevenue',                # LIVE total revenue
            'debtToEquity',                # LIVE debt to equity
            'revenuePerShare',             # LIVE revenue per share
            'returnOnAssets',              # LIVE ROA
            'returnOnEquity',              # LIVE ROE
            'grossProfits',                # LIVE gross profits
            'freeCashflow',                # LIVE free cash flow
            'operatingCashflow',           # LIVE operating cash flow
            'earningsGrowth',              # LIVE earnings growth
            'revenueGrowth',               # LIVE revenue growth
            'grossMargins',                # LIVE gross margins
            'ebitdaMargins',               # LIVE EBITDA margins
            'operatingMargins',            # LIVE operating margins
            'profitMargins',               # LIVE profit margins
            'financialCurrency'            # Currency
        ]
        
        # Filter to only available metrics
        available_metrics = [m for m in notebook_metrics if m in fin_data_df.index]
        display_df = fin_data_df.loc[available_metrics]
        
        print(f"✅ Retrieved {len(available_metrics)} LIVE metrics for {len(tickers)} stocks")
        
        # Convert to dict and clean inf/-inf/nan values
        result = display_df.to_dict()
        cleaned_result = {}
        for ticker in result:
            cleaned_result[ticker] = {}
            for metric in result[ticker]:
                cleaned_result[ticker][metric] = clean_value(result[ticker][metric])
        
        return {
            "data": cleaned_result,
            "tickers": tickers,
            "metrics": available_metrics
        }
        
    except Exception as e:
        print(f"❌ Error fetching LIVE data: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@app.post("/chatbot_response")
def chatbot_response(user_input: QueryRequest) -> dict:
    print(f"Received query: {user_input.query}")
    print(f"Model type: {user_input.model_type}, Model name: {user_input.model_name}")
    # types
    user_query = user_input.query
    model_type = user_input.model_type
    model_name = user_input.model_name
    
    try:
        retrieved_chunks = query_chromadb(user_query, top_k=3)
        print(f"Retrieved {len(retrieved_chunks)} relevant chunks.")
        
        answer = generate_answer(
            user_query, 
            retrieved_chunks, 
            model_type=model_type,
            model_name=model_name
        )
        print("Generated answer successfully.")
        
        return {
            "answer": answer,
            "sources": retrieved_chunks,
            "model_used": f"{model_type}: {model_name}"
        }
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Error details:\n{error_details}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")