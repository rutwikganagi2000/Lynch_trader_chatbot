import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import List, Optional
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from sklearn.cluster import KMeans
import yahoo_fin.stock_info as si
from yahooquery import Ticker
import warnings
import math
import time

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

def fetch_data_with_retry(tickers, max_retries=3, batch_size=10):
    """Fetch financial data with retry logic and batching"""
    
    if len(tickers) > batch_size:
        print(f"Processing {len(tickers)} stocks in batches of {batch_size}...")
        all_data = {}
        
        for i in range(0, len(tickers), batch_size):
            batch = tickers[i:i+batch_size]
            print(f"Fetching batch {i//batch_size + 1}: {batch}")
            
            for attempt in range(max_retries):
                try:
                    ticker_obj = Ticker(batch, asynchronous=True, validate=True)
                    
                    summary_detail = ticker_obj.summary_detail
                    key_stats = ticker_obj.key_stats
                    financial_data = ticker_obj.financial_data
                    
                    batch_df = pd.DataFrame(summary_detail)
                    
                    try:
                        batch_df = pd.concat([batch_df, pd.DataFrame(key_stats)])
                    except:
                        pass
                    
                    try:
                        batch_df = pd.concat([batch_df, pd.DataFrame(financial_data)])
                    except:
                        pass
                    
                    batch_df = batch_df[~batch_df.index.duplicated(keep='first')]
                    
                    for ticker in batch:
                        if ticker in batch_df.columns:
                            all_data[ticker] = batch_df[ticker]
                    
                    print(f"✅ Batch {i//batch_size + 1} complete")
                    break
                    
                except Exception as e:
                    print(f"⚠️ Attempt {attempt + 1} failed: {e}")
                    if attempt == max_retries - 1:
                        print(f"❌ Failed after {max_retries} attempts")
                    else:
                        time.sleep(2)
            
            time.sleep(0.5)
        
        if all_data:
            return pd.DataFrame(all_data)
        else:
            raise Exception("Failed to fetch data")
    
    else:
        print(f"Fetching {len(tickers)} stocks...")
        
        for attempt in range(max_retries):
            try:
                ticker_obj = Ticker(tickers, asynchronous=True, validate=True)
                
                summary_detail = ticker_obj.summary_detail
                key_stats = ticker_obj.key_stats
                financial_data = ticker_obj.financial_data
                
                fin_data_df = pd.DataFrame(summary_detail)
                
                try:
                    fin_data_df = pd.concat([fin_data_df, pd.DataFrame(key_stats)])
                except:
                    pass
                
                try:
                    fin_data_df = pd.concat([fin_data_df, pd.DataFrame(financial_data)])
                except:
                    pass
                
                fin_data_df = fin_data_df[~fin_data_df.index.duplicated(keep='first')]
                
                return fin_data_df
                
            except Exception as e:
                print(f"⚠️ Attempt {attempt + 1} failed: {e}")
                if attempt == max_retries - 1:
                    raise Exception(f"Failed after {max_retries} attempts: {str(e)}")
                time.sleep(2)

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

@app.post("/kmeans_analysis")
def kmeans_clustering_analysis(request: StockListRequest):
    """K-Means clustering - Explicitly using totalCash for Value and totalCashPerShare for Quality axes."""
    try:
        tickers = request.tickers
        
        if len(tickers) > 30:
            raise HTTPException(status_code=400, detail=f"Too many stocks. Limit to 30.")
        
        if len(tickers) < 4:
            raise HTTPException(status_code=400, detail="Need at least 4 stocks")
        
        print(f"🎯 K-Means for {len(tickers)} stocks...")
        
        # 1. Fetch Data
        fin_data_df = fetch_data_with_retry(tickers, max_retries=3, batch_size=10)
        data_full = fin_data_df.T
        data = data_full.fillna(0)
        data_numeric = data.select_dtypes(include=[np.number])
        
        # 2. Define Columns to Drop (Non-numeric or non-financial columns)
        exclude_cols = ['maxAge','currentPrice','targetHighPrice', 'targetLowPrice', 
                       'targetMeanPrice', 'targetMedianPrice', 'recommendationMean', 
                       'recommendationKey', 'numberOfAnalystOpinions','financialCurrency']
        
        cols_to_drop = [col for col in exclude_cols if col in data_numeric.columns]
        
        # Base DataFrame with all remaining features for Clustering
        X_base_df = data_numeric.drop(columns=cols_to_drop, errors='ignore')
        
        # 3. Explicitly Define Plot Axes
        value_metric = 'totalCash'
        quality_metric = 'totalCashPerShare'
        
        if value_metric not in X_base_df.columns or quality_metric not in X_base_df.columns:
            raise HTTPException(status_code=500, detail=f"Missing core features: {value_metric} or {quality_metric} not found in fetched data.")

        # 4. Order Columns: Ensure Value and Quality are the first two columns (indices 0 and 1)
        ordered_cols = [value_metric, quality_metric] + [
            col for col in X_base_df.columns if col not in [value_metric, quality_metric]
        ]
        
        X_df = X_base_df[ordered_cols]
        X = X_df.to_numpy()
        
        print(f"Plot X-Axis (Value): {value_metric} (X[:, 0])")
        print(f"Plot Y-Axis (Quality): {quality_metric} (X[:, 1])")
        
        # Handle inf/NaN values before scaling
        X = np.nan_to_num(X, nan=0.0, posinf=1.0, neginf=0.0)
        
        # 5. Scaling
        scaler = MinMaxScaler()
        X = scaler.fit_transform(X)
        
        # 6. K-Means Clustering
        model = KMeans(n_clusters=4, random_state=100)
        model.fit(X)
        yhat = model.predict(X)
        clusters = np.unique(yhat)
        
        # 7. Calculate and Sort Clusters
        cluster_info_list = []
        for cluster_id in clusters:
            cluster_mask = yhat == cluster_id
            cluster_stocks = data.index[cluster_mask].tolist()
            cluster_points = X[cluster_mask]
            
            # Use X[..., 0] (totalCash) and X[..., 1] (totalCashPerShare) for mean V/Q
            mean_value = float(cluster_points[:, 0].mean())
            mean_quality = float(cluster_points[:, 1].mean()) if cluster_points.shape[1] > 1 else 0
            
            # MODIFICATION: Base the overall score *only* on the plotted axes 
            # (Value and Quality) to align recommendations with the scatter plot visuals.
            if cluster_points.shape[1] > 1:
                # Calculate the mean of the first two axes (Value and Quality)
                overall_score = float(np.mean(cluster_points[:, :2]))
            else:
                overall_score = mean_value
            
            cluster_info_list.append({
                'cluster_id': int(cluster_id),
                'stocks': cluster_stocks,
                'mean_value': mean_value,
                'mean_quality': mean_quality,
                'overall_score': overall_score,
                'stock_count': len(cluster_stocks)
            })
        
        # Sort by overall_score (which is now the mean of scaled Value and Quality)
        cluster_info_list.sort(key=lambda x: x['overall_score'], reverse=True)
        
        long_cluster = cluster_info_list[0]
        short_cluster = cluster_info_list[-1]
        
        print(f"\n✅ LONG: {long_cluster['stocks']}")
        print(f"✅ SHORT: {short_cluster['stocks']}")
        
        # 8. Prepare Scatter Plot Data
        scatter_data = []
        for i, ticker in enumerate(data.index):
            scatter_data.append({
                'ticker': ticker,
                'value': float(X[i, 0]),
                'quality': float(X[i, 1]),
                'cluster': int(yhat[i])
            })
        
        return {
            "scatter_data": scatter_data,
            "clusters": cluster_info_list,
            "long_stocks": long_cluster['stocks'],
            "short_stocks": short_cluster['stocks'],
            "n_clusters": 4,
            "features_used": list(X_df.columns)[:10]
        }
        
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {str(e)}")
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
        retrieved_chunks = query_chromadb(user_query, top_k=5)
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