import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
from datetime import datetime

API_URL = "http://localhost:8000"

# Page configuration
st.set_page_config(
    page_title="Peter Lynch Trading Assistant",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session states
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'stock_list' not in st.session_state:
    # Load default Dow Jones stocks
    try:
        response = requests.get(f"{API_URL}/dow_jones_stocks", timeout=5)
        if response.status_code == 200:
            st.session_state.stock_list = response.json()['stocks']
        else:
            st.session_state.stock_list = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'JPM', 'GS']
    except:
        st.session_state.stock_list = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'JPM', 'GS']

st.sidebar.title("🧭 Navigation")
page = st.sidebar.radio(
    "Go to", 
    ["Talk with Lynch", "Financial Dashboard", "K-Means Clustering Analysis"]
)

st.sidebar.markdown("---")
st.sidebar.info("💡 **Peter Lynch Investment System**\n\n🔴 LIVE DATA from Yahoo Finance")

# Stock Management in Sidebar
st.sidebar.markdown("---")
st.sidebar.subheader("📋 Manage Stocks")

# Initialize common stock list for suggestions (you can expand this)
if 'all_available_tickers' not in st.session_state:
    st.session_state.all_available_tickers = [
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'BRK.B', 'V', 'UNH',
        'JPM', 'JNJ', 'WMT', 'XOM', 'PG', 'MA', 'HD', 'CVX', 'MRK', 'ABBV',
        'KO', 'PEP', 'COST', 'AVGO', 'ADBE', 'MCD', 'NFLX', 'CRM', 'CSCO', 'AMD',
        'INTC', 'TMO', 'DIS', 'ABT', 'NKE', 'DHR', 'VZ', 'PFE', 'TXN', 'NEE',
        'AMGN', 'HON', 'UNP', 'BMY', 'LOW', 'RTX', 'UPS', 'QCOM', 'BA', 'SBUX',
        'IBM', 'INTU', 'CAT', 'GS', 'AXP', 'SPGI', 'DE', 'BLK', 'GILD', 'AMT',
        'MMM', 'SHW', 'TRV', 'BKNG', 'MDLZ', 'CI', 'ZTS', 'ADP', 'ISRG', 'NOW',
        'GE', 'MMC', 'CB', 'SO', 'DUK', 'EOG', 'PLD', 'REGN', 'TGT', 'SCHW',
        'CVS', 'MO', 'USB', 'BSX', 'CME', 'CL', 'LMT', 'SYK', 'EL', 'LRCX'
    ]

# Multi-select for adding/removing stocks
st.sidebar.markdown("**Select Stocks:**")

# Get available tickers not in current list (for adding)
available_to_add = [t for t in st.session_state.all_available_tickers if t not in st.session_state.stock_list]

# Multi-select for adding stocks
selected_to_add = st.sidebar.multiselect(
    "Add stocks to your portfolio:",
    options=sorted(available_to_add),
    default=[],
    key="stocks_to_add",
    help="Select one or more stocks to add"
)

if st.sidebar.button("➕ Add Selected Stocks", use_container_width=True):
    if selected_to_add:
        for ticker in selected_to_add:
            if ticker not in st.session_state.stock_list:
                st.session_state.stock_list.append(ticker)
        st.sidebar.success(f"✅ Added {len(selected_to_add)} stock(s)!")
        st.rerun()
    else:
        st.sidebar.warning("Please select stocks to add")

st.sidebar.markdown("---")

# Display current stocks in a collapsible dropdown
with st.sidebar.expander(f"📊 Current Portfolio ({len(st.session_state.stock_list)} stocks)", expanded=True):
    if st.session_state.stock_list:
        # Multi-select for removing stocks
        selected_to_remove = st.multiselect(
            "Select stocks to remove:",
            options=sorted(st.session_state.stock_list),
            default=[],
            key="stocks_to_remove",
            help="Select one or more stocks to remove"
        )
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("❌ Remove Selected", use_container_width=True):
                if selected_to_remove:
                    for ticker in selected_to_remove:
                        if ticker in st.session_state.stock_list:
                            st.session_state.stock_list.remove(ticker)
                    st.success(f"🗑️ Removed {len(selected_to_remove)} stock(s)!")
                    st.rerun()
                else:
                    st.warning("Please select stocks to remove")
        
        with col2:
            if st.button("🗑️ Clear All", use_container_width=True):
                st.session_state.stock_list = []
                st.rerun()
        
        # Display current stocks as a list
        st.markdown("**Active Stocks:**")
        for ticker in sorted(st.session_state.stock_list):
            st.markdown(f"✓ {ticker}")
    else:
        st.info("No stocks in portfolio. Add stocks above!")

st.sidebar.markdown("---")

# Quick actions
st.sidebar.markdown("**Quick Actions:**")
col1, col2 = st.sidebar.columns(2)

with col1:
    if st.button("🔄 Dow Jones", use_container_width=True):
        try:
            response = requests.get(f"{API_URL}/dow_jones_stocks", timeout=5)
            if response.status_code == 200:
                result = response.json()
                st.session_state.stock_list = result['stocks']
                st.sidebar.success(f"✅ Loaded {result['count']} stocks")
                st.rerun()
        except Exception as e:
            st.sidebar.error(f"Error: {str(e)}")

with col2:
    if st.button("⭐ Tech Giants", use_container_width=True):
        tech_stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'NFLX']
        st.session_state.stock_list = tech_stocks
        st.sidebar.success(f"✅ Loaded {len(tech_stocks)} tech stocks")
        st.rerun()

# Custom ticker input (for tickers not in the preset list)
st.sidebar.markdown("---")
with st.sidebar.expander("➕ Add Custom Ticker"):
    custom_ticker = st.text_input(
        "Enter ticker symbol:",
        placeholder="e.g., TSLA",
        key="custom_ticker_input"
    ).upper()
    
    if st.button("Add Custom Ticker", use_container_width=True):
        if custom_ticker:
            if custom_ticker not in st.session_state.stock_list:
                st.session_state.stock_list.append(custom_ticker)
                # Also add to available tickers for future use
                if custom_ticker not in st.session_state.all_available_tickers:
                    st.session_state.all_available_tickers.append(custom_ticker)
                st.success(f"✅ Added {custom_ticker}!")
                st.rerun()
            else:
                st.warning(f"{custom_ticker} already in portfolio!")
        else:
            st.warning("Please enter a ticker symbol")


# ==================== PAGE 1: Talk with Lynch ====================
if page == "Talk with Lynch":
    st.title("💬 Talk with Lynch")
    st.markdown("Ask me anything about trading, technical analysis, or investment strategies!")
    
    # Model Selector
    st.markdown("---")
    col1, col2 = st.columns([2, 1])
    
    with col1:
        model_provider = st.selectbox(
            "🤖 Select AI Model Provider:",
            options=["OpenAI", "Google FLAN-T5"],
            index=0,
            help="Choose which AI model to use for generating responses"
        )
    
    with col2:
        if model_provider == "OpenAI":
            model_options = {
                "GPT-4o Mini": "gpt-4o-mini",
                "GPT-4": "gpt-4",
                "GPT-3.5 Turbo": "gpt-3.5-turbo"
            }
            selected_model_display = st.selectbox(
                "Model Version:",
                options=list(model_options.keys()),
                index=0
            )
            selected_model = model_options[selected_model_display]
            model_type = "openai"
        else:  # Google FLAN-T5
            model_options = {
                "FLAN-T5 Small": "google/flan-t5-small",
                "FLAN-T5 Base": "google/flan-t5-base",
                "FLAN-T5 Large": "google/flan-t5-large"
            }
            selected_model_display = st.selectbox(
                "Model Version:",
                options=list(model_options.keys()),
                index=1
            )
            selected_model = model_options[selected_model_display]
            model_type = "flan"
    
    # Display model info
    if model_type == "openai":
        st.info(f"🤖 Using **{selected_model_display}** - Fast, high-quality responses with GPT technology")
    else:
        st.info(f"🤖 Using **{selected_model_display}** - Open-source Google model, runs locally")
    
    st.markdown("---")
    
    # Display chat history
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.chat_history:
            if message['role'] == 'user':
                st.chat_message("user").write(message['content'])
            else:
                with st.chat_message("assistant"):
                    st.write(message['content'])
                    # Show which model was used
                    if 'model_info' in message:
                        st.caption(f"🤖 {message['model_info']}")
    
    # Chat input
    user_query = st.chat_input("Type your question here...")
    
    if user_query:
        # Add user message to chat history
        st.session_state.chat_history.append({
            'role': 'user',
            'content': user_query
        })
        
        # Display user message
        st.chat_message("user").write(user_query)
        
        # Call backend API
        with st.spinner(f"🤖 Thinking with {selected_model_display}..."):
            try:
                response = requests.post(
                    f"{API_URL}/chatbot_response",
                    json={
                        "query": user_query,
                        "model_type": model_type,
                        "model_name": selected_model
                    },
                    timeout=60  # Increased timeout for FLAN models
                )
                
                if response.status_code == 200:
                    result = response.json()
                    bot_response = result.get('answer', 'No response received.')
                    model_used = result.get('model_used', 'Unknown')
                else:
                    bot_response = f"Error: {response.status_code} - {response.text}"
                    model_used = None
                    
            except requests.exceptions.RequestException as e:
                bot_response = f"Connection error: {str(e)}"
                model_used = None
        
        # Add bot response to chat history
        st.session_state.chat_history.append({
            'role': 'assistant',
            'content': bot_response,
            'model_info': model_used
        })
        
        # Display bot response
        with st.chat_message("assistant"):
            st.write(bot_response)
            if model_used:
                st.caption(f"🤖 {model_used}")
    
    # Clear chat button and model info
    col1, col2 = st.columns([3, 1])
    with col1:
        if st.button("🗑️ Clear Chat History"):
            st.session_state.chat_history = []
            st.rerun()
    
    with col2:
        st.caption(f"💬 {len(st.session_state.chat_history)//2} messages")


# ==================== PAGE 2: Financial Dashboard - LIVE DATA ====================
elif page == "Financial Dashboard":
    st.title("📊 Financial Metrics Dashboard")
    
    # Prominent LIVE DATA indicator
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown("### 🔴 LIVE DATA from Yahoo Finance API")
    with col2:
        st.caption(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    with col3:
        if st.button("🔄 Refresh Data"):
            st.rerun()
    
    st.markdown("**Displaying real-time financial metrics for selected stocks**")
    
    if not st.session_state.stock_list:
        st.warning("⚠️ No stocks to display. Please add stocks from the sidebar.")
    else:
        with st.spinner(f"🔴 Fetching LIVE data for {len(st.session_state.stock_list)} stocks from Yahoo Finance..."):
            try:
                response = requests.post(
                    f"{API_URL}/financial_data",
                    json={"tickers": st.session_state.stock_list},
                    timeout=60
                )
                
                if response.status_code == 200:
                    data = response.json()
                    financial_data = data['data']
                    metrics = data['metrics']
                    
                    st.success(f"✅ LIVE DATA LOADED: {len(metrics)} metrics for {len(data['tickers'])} stocks")
                    
                    df = pd.DataFrame(financial_data)

                    # ===== STOCK FILTER SECTION =====
                    st.markdown("---")
                    st.subheader("🎯 Select Stocks to Analyze")
                    
                    # Initialize selected_stocks in session state if not exists
                    if 'selected_stocks_filter' not in st.session_state:
                        st.session_state.selected_stocks_filter = []
                    
                    if 'applied_stocks_filter' not in st.session_state:
                        st.session_state.applied_stocks_filter = []
                    
                    col1, col2 = st.columns([4, 1])
                    
                    with col1:
                        # Multi-select for stocks (empty by default)
                        selected_stocks = st.multiselect(
                            "Choose stocks to display (leave empty for all):",
                            options=sorted(st.session_state.stock_list),
                            default=st.session_state.selected_stocks_filter,
                            help="Select one or more stocks to analyze. Leave empty to analyze all stocks.",
                            key="stock_multiselect"
                        )
                        # Update session state with current selection (not yet applied)
                        st.session_state.selected_stocks_filter = selected_stocks
                    
                    with col2:
                        st.markdown("&nbsp;")  # Spacing to align with multiselect
                        # Apply button
                        if st.button("🔍 Apply Filter", use_container_width=True, type="primary"):
                            st.session_state.applied_stocks_filter = selected_stocks
                            st.rerun()
                    
                    # Quick action buttons
                    col1, col2, col3 = st.columns([1, 1, 1])
                    
                    with col1:
                        # Quick select all button
                        if st.button("✅ Select All", use_container_width=True):
                            st.session_state.selected_stocks_filter = sorted(st.session_state.stock_list)
                            st.session_state.applied_stocks_filter = sorted(st.session_state.stock_list)
                            st.rerun()
                    
                    with col2:
                        # Quick clear button
                        if st.button("❌ Clear Selection", use_container_width=True):
                            st.session_state.selected_stocks_filter = []
                            st.session_state.applied_stocks_filter = []
                            st.rerun()
                    
                    with col3:
                        # Reset to show all
                        if st.button("🔄 Reset to All", use_container_width=True):
                            st.session_state.selected_stocks_filter = []
                            st.session_state.applied_stocks_filter = []
                            st.rerun()
                    
                    # Use the APPLIED filter for actual analysis
                    applied_stocks = st.session_state.applied_stocks_filter
                    
                    # Display current filter status
                    if applied_stocks:
                        st.success(f"✅ **Currently analyzing {len(applied_stocks)} stock(s)**: {', '.join(applied_stocks)}")
                    else:
                        st.success(f"✅ **Currently analyzing ALL {len(st.session_state.stock_list)} stocks** (no filter applied)")
                    
                    # Show pending changes notification
                    if selected_stocks != applied_stocks:
                        if selected_stocks:
                            st.warning(f"⚠️ **Filter pending**: {len(selected_stocks)} stock(s) selected. Click '🔍 Apply Filter' to update analysis.")
                        else:
                            st.warning(f"⚠️ **Filter pending**: Will show all stocks. Click '🔍 Apply Filter' to update analysis.")
                    
                    # ===== FILTER DATAFRAME BASED ON APPLIED SELECTION =====
                    # Use applied_stocks instead of selected_stocks
                    if applied_stocks:
                        df_filtered = df[applied_stocks]
                        stocks_to_analyze = applied_stocks
                    else:
                        df_filtered = df  # Use all stocks
                        stocks_to_analyze = st.session_state.stock_list
                    
                    st.markdown("---")

                    # ===== FUNDAMENTAL RATIOS SELECTOR =====
                    st.markdown("---")
                    st.subheader("📋 Fundamental Ratios Analysis")
                    
                    # Define ratio categories
                    ratio_categories = {
                        "All": {
                        "metrics": [
                            'maxAge',
                            'currentPrice',
                            'targetHighPrice','targetLowPrice','targetMeanPrice', 'targetMedianPrice','recommendationMean',
                            'recommendationKey','numberOfAnalystOpinions','totalCash','totalCashPerShare','ebitda','totalDebt',
                            'quickRatio','currentRatio','totalRevenue','debtToEquity','revenuePerShare','returnOnAssets',
                            'returnOnEquity','grossProfits','freeCashflow','operatingCashflow','earningsGrowth',
                            'revenueGrowth','grossMargins','ebitdaMargins','operatingMargins', 
                            'profitMargins','financialCurrency'
                        ],
                            "description": "All available fundamental metrics"
                        },
                        "Profitability Ratios": {
                            "metrics": [
                                'returnOnEquity', 'returnOnAssets', 'profitMargins',
                                'grossMargins', 'ebitdaMargins', 'operatingMargins',
                                'grossProfits', 'ebitda'
                            ],
                            "description": "Measures how efficiently a company generates profit from its operations"
                        },
                        "Liquidity Ratios": {
                            "metrics": [
                                'currentRatio', 'quickRatio', 'totalCash', 
                                'totalCashPerShare', 'freeCashflow', 'operatingCashflow'
                            ],
                            "description": "Measures a company's ability to meet short-term financial obligations"
                        },
                        "Growth Metrics": {
                            "metrics": [
                                'earningsGrowth', 'revenueGrowth', 'totalRevenue',
                                'revenuePerShare', 'grossProfits'
                            ],
                            "description": "Measures how quickly a company is expanding its business and revenues"
                        },
                        "Valuation Metrics": {
                            "metrics": [
                                'currentPrice', 'targetMeanPrice', 'targetMedianPrice',
                                'debtToEquity', 'totalDebt', 'freeCashflow',
                                'operatingCashflow', 'ebitda'
                            ],
                            "description": "Measures company's financial health and market value relative to fundamentals"
                        }
                    }
                    
                    # Ratio selector dropdown
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        selected_category = st.selectbox(
                            "Select Ratio Category:",
                            options=list(ratio_categories.keys()),
                            index=0,
                            help="Choose which fundamental ratios to display"
                        )
                    
                    with col2:
                        st.metric("Category", selected_category, delta=None)
                    
                    # Show category description
                    st.info(f"📖 **{selected_category}**: {ratio_categories[selected_category]['description']}")
                    
                    # Filter metrics based on selection
                    selected_metrics = ratio_categories[selected_category]['metrics']
                    available_selected_metrics = [m for m in selected_metrics if m in df_filtered.index]
                    
                    if available_selected_metrics:
                        filtered_df = df_filtered.loc[available_selected_metrics].T  # Transpose: stocks as rows
                        
                        st.markdown(f"### 📊 {selected_category} - Live Data Table")
                        st.caption(f"🔴 Real-time data for {len(filtered_df)} stocks | {len(available_selected_metrics)} metrics")
                        
                        # Format the dataframe for better display
                        formatted_df = filtered_df.copy()
                        
                         # Format numeric columns
                        # for col in formatted_df.columns:
                        #     if col in ['returnOnEquity', 'returnOnAssets', 'profitMargins', 
                        #               'grossMargins', 'ebitdaMargins', 'operatingMargins',
                        #               'earningsGrowth', 'revenueGrowth']:
                        #         # Convert decimals to percentages
                        #         formatted_df[col] = formatted_df[col].apply(
                        #             lambda x: f"{x*100:.2f}%" if pd.notna(x) else "N/A"
                        #         )
                        #     elif col in ['currentPrice', 'targetMeanPrice', 'targetMedianPrice',
                        #                 'totalCashPerShare', 'revenuePerShare']:
                        #         # Format as currency
                        #         formatted_df[col] = formatted_df[col].apply(
                        #             lambda x: f"${x:.2f}" if pd.notna(x) else "N/A"
                        #         )
                        #     elif col in ['totalCash', 'totalDebt', 'freeCashflow', 
                        #                 'operatingCashflow', 'totalRevenue', 'grossProfits', 'ebitda']:
                        #         # Format large numbers in billions
                        #         formatted_df[col] = formatted_df[col].apply(
                        #             lambda x: f"${x/1e9:.2f}B" if pd.notna(x) else "N/A"
                        #         )
                        #     elif col in ['currentRatio', 'quickRatio', 'debtToEquity']:
                        #         # Format ratios
                        #         formatted_df[col] = formatted_df[col].apply(
                        #             lambda x: f"{x:.2f}" if pd.notna(x) else "N/A"
                        #         )
                        
                        # Display the formatted table
                        st.dataframe(
                            formatted_df,
                            use_container_width=True,
                            height=400
                        )
                        
                        # Download button
                        csv = filtered_df.to_csv()
                        st.download_button(
                            label=f"📥 Download {selected_category} as CSV",
                            data=csv,
                            file_name=f"{selected_category.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                            mime="text/csv"
                        )
                        
                        # ===== METRIC EXPLANATIONS DROPDOWN =====
                        st.markdown("---")
                        st.markdown("### 📚 Metric Definitions")
                        
                        # Define explanations for each metric
                        metric_explanations = {
                            "currentPrice": "**Current Price**: The latest trading price of the stock in the market.",
                            "targetMeanPrice": "**Target Mean Price**: Average price target set by financial analysts.",
                            "targetMedianPrice": "**Target Median Price**: Median price target set by financial analysts.",
                            
                            "returnOnEquity": "**Return on Equity (ROE)**: Measures profitability by revealing how much profit a company generates with shareholders' equity. Formula: Net Income / Shareholder's Equity. Higher is better (>15% is good).",
                            "returnOnAssets": "**Return on Assets (ROA)**: Indicates how profitable a company is relative to its total assets. Formula: Net Income / Total Assets. Higher is better (>5% is good).",
                            "profitMargins": "**Profit Margin**: Shows what percentage of revenue is actual profit. Formula: Net Income / Revenue. Higher is better (>10% is good).",
                            "grossMargins": "**Gross Margin**: Percentage of revenue remaining after direct costs. Formula: (Revenue - COGS) / Revenue. Higher is better (>40% is good).",
                            "ebitdaMargins": "**EBITDA Margin**: Operating performance before interest, taxes, depreciation, and amortization. Higher is better (>15% is good).",
                            "operatingMargins": "**Operating Margin**: Profit from operations as percentage of revenue. Formula: Operating Income / Revenue. Higher is better (>15% is good).",
                            "grossProfits": "**Gross Profits**: Total revenue minus cost of goods sold (COGS). Indicates basic profitability.",
                            "ebitda": "**EBITDA**: Earnings Before Interest, Taxes, Depreciation, and Amortization. Measures operating performance.",
                            
                            "currentRatio": "**Current Ratio**: Measures ability to pay short-term obligations. Formula: Current Assets / Current Liabilities. Above 1.0 is healthy, above 2.0 is very good.",
                            "quickRatio": "**Quick Ratio (Acid Test)**: More stringent liquidity measure excluding inventory. Formula: (Current Assets - Inventory) / Current Liabilities. Above 1.0 is good.",
                            "totalCash": "**Total Cash**: Cash and cash equivalents available. More cash = better financial flexibility.",
                            "totalCashPerShare": "**Cash Per Share**: Total cash divided by outstanding shares. Higher indicates better liquidity per share.",
                            "freeCashflow": "**Free Cash Flow (FCF)**: Cash available after capital expenditures. Formula: Operating Cash Flow - CapEx. Positive is good, higher is better.",
                            "operatingCashflow": "**Operating Cash Flow (OCF)**: Cash generated from normal business operations. Positive and growing is ideal.",
                            
                            "earningsGrowth": "**Earnings Growth**: Year-over-year change in earnings. Positive growth is good, sustained >10% is excellent.",
                            "revenueGrowth": "**Revenue Growth**: Year-over-year change in total revenue. Positive growth indicates expanding business.",
                            "totalRevenue": "**Total Revenue**: Total income from sales before any expenses. Bigger companies have higher revenue.",
                            "revenuePerShare": "**Revenue Per Share**: Total revenue divided by outstanding shares. Increasing trend is positive.",
                            
                            "debtToEquity": "**Debt-to-Equity Ratio**: Measures financial leverage. Formula: Total Debt / Shareholder's Equity. Below 1.0 is conservative, below 2.0 is acceptable, above 2.0 may be risky.",
                            "totalDebt": "**Total Debt**: Sum of short-term and long-term debt. Lower relative to assets is better.",
                        }
                        
                        # Get explanations for currently displayed metrics
                        displayed_metric_explanations = {
                            metric: explanation 
                            for metric, explanation in metric_explanations.items() 
                            if metric in available_selected_metrics
                        }
                        
                        if displayed_metric_explanations:
                            explanation_choice = st.selectbox(
                                "Select a metric to see its definition:",
                                options=["Select a metric..."] + list(displayed_metric_explanations.keys()),
                                format_func=lambda x: x.replace('_', ' ').title() if x != "Select a metric..." else x
                            )
                            
                            if explanation_choice != "Select a metric...":
                                st.markdown(displayed_metric_explanations[explanation_choice])
                                
                                # Add interpretation guide based on category
                                if selected_category == "Profitability Ratios":
                                    st.success("💡 **Quick Interpretation**: Higher percentages indicate better profitability. Compare against industry averages and competitors.")
                                elif selected_category == "Liquidity Ratios":
                                    st.success("💡 **Quick Interpretation**: Ratios > 1.0 indicate good liquidity. Very high ratios (>3) might indicate inefficient use of assets.")
                                elif selected_category == "Growth Metrics":
                                    st.success("💡 **Quick Interpretation**: Positive and consistent growth is ideal. Compare growth rates to industry peers and historical performance.")
                                elif selected_category == "Valuation Metrics":
                                    st.success("💡 **Quick Interpretation**: Lower debt and higher cash flow indicate better financial health. Price targets above current price suggest potential upside.")
                            
                            # Show all explanations in expander
                            with st.expander("📖 View All Metric Definitions"):
                                for metric, explanation in displayed_metric_explanations.items():
                                    st.markdown(explanation)
                                    st.markdown("---")
                        
                    else:
                        st.warning(f"No data available for {selected_category}")
                    
                    st.markdown("---")
                    
                    # ===== LIVE VISUALIZATIONS =====
                    st.header("📊 Live Visual Analysis - 18 Charts")
                    st.caption("🔴 All charts display real-time data from Yahoo Finance")
                    
                    tab1, tab2, tab3, tab4, tab5 = st.tabs([
                        "💰 Price & Valuation", 
                        "💵 Cash & Debt", 
                        "📈 Profitability", 
                        "📊 Growth & Revenue",
                        "🎯 Analyst Ratings"
                    ])
                    
                    # ===== TAB 1: PRICE & VALUATION (LIVE) =====
                    with tab1:
                        st.subheader("💰 Price & Valuation Metrics (LIVE)")
                        
                        # Chart 1: Current Price (LIVE)
                        if 'currentPrice' in df_filtered.index:
                            price_data = df_filtered.loc['currentPrice'].dropna()
                            if len(price_data) > 0:
                                fig1 = go.Figure(data=[
                                    go.Bar(
                                        x=price_data.index,
                                        y=price_data.values,
                                        text=[f"${x:.2f}" for x in price_data.values],
                                        textposition='outside',
                                        marker_color='skyblue'
                                    )
                                ])
                                fig1.update_layout(
                                    title="🔴 LIVE Current Stock Prices ($)",
                                    xaxis_title="Stock",
                                    yaxis_title="Price ($)",
                                    height=400
                                )
                                st.plotly_chart(fig1, use_container_width=True)
                        
                        # Chart 2: Price Targets vs Current (LIVE)
                        if all(x in df_filtered.index for x in ['targetHighPrice', 'targetMeanPrice', 'targetLowPrice', 'currentPrice']):
                            tickers_with_targets = df_filtered.columns[df_filtered.loc['targetMeanPrice'].notna()].tolist()
                            
                            if tickers_with_targets:
                                fig2 = go.Figure()
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df_filtered.loc['targetHighPrice'][tickers_with_targets],
                                    mode='markers',
                                    name='Target High',
                                    marker=dict(size=12, symbol='triangle-up', color='green')
                                ))
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df_filtered.loc['targetMeanPrice'][tickers_with_targets],
                                    mode='markers+lines',
                                    name='Target Mean',
                                    marker=dict(size=14, color='orange'),
                                    line=dict(width=2, dash='dot')
                                ))
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df_filtered.loc['targetLowPrice'][tickers_with_targets],
                                    mode='markers',
                                    name='Target Low',
                                    marker=dict(size=12, symbol='triangle-down', color='red')
                                ))
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df_filtered.loc['currentPrice'][tickers_with_targets],
                                    mode='markers',
                                    name='Current Price (LIVE)',
                                    marker=dict(size=16, symbol='diamond', color='blue')
                                ))
                                
                                fig2.update_layout(
                                    title="🔴 LIVE Price Targets vs Current Price",
                                    xaxis_title="Stock",
                                    yaxis_title="Price ($)",
                                    height=500,
                                    hovermode='x unified'
                                )
                                st.plotly_chart(fig2, use_container_width=True)
                        
                        # Chart 3: Target Median vs Current (LIVE)
                        if 'targetMedianPrice' in df_filtered.index and 'currentPrice' in df_filtered.index:
                            valid_tickers = df_filtered.columns[(df_filtered.loc['targetMedianPrice'].notna()) & (df_filtered.loc['currentPrice'].notna())].tolist()
                            
                            if valid_tickers:
                                fig3 = go.Figure()
                                
                                fig3.add_trace(go.Bar(
                                    name='Target Median',
                                    x=valid_tickers,
                                    y=df_filtered.loc['targetMedianPrice'][valid_tickers],
                                    marker_color='lightcoral'
                                ))
                                
                                fig3.add_trace(go.Bar(
                                    name='Current Price (LIVE)',
                                    x=valid_tickers,
                                    y=df_filtered.loc['currentPrice'][valid_tickers],
                                    marker_color='lightblue'
                                ))
                                
                                fig3.update_layout(
                                    title="🔴 LIVE Target Median vs Current Price",
                                    xaxis_title="Stock",
                                    yaxis_title="Price ($)",
                                    barmode='group',
                                    height=450
                                )
                                st.plotly_chart(fig3, use_container_width=True)
                                
                                # Chart 4: Upside Potential Table
                                st.markdown("**💡 Upside/Downside Potential**")
                                upside_data = []
                                for ticker in valid_tickers:
                                    current = df_filtered.loc['currentPrice', ticker]
                                    target = df_filtered.loc['targetMedianPrice', ticker]
                                    upside = ((target - current) / current) * 100
                                    upside_data.append({
                                        'Stock': ticker,
                                        'Current': f"${current:.2f}",
                                        'Target': f"${target:.2f}",
                                        'Upside %': f"{upside:+.1f}%"
                                    })
                                
                                upside_df = pd.DataFrame(upside_data)
                                st.dataframe(upside_df, use_container_width=True, hide_index=True)
                    
                    # ===== TAB 2: CASH & DEBT (LIVE) =====
                    with tab2:
                        st.subheader("💵 Cash, Debt & Liquidity (LIVE)")
                        
                        # Chart 5: Total Cash vs Total Debt (LIVE)
                        if 'totalCash' in df_filtered.index and 'totalDebt' in df_filtered.index:
                            cash_data = df_filtered.loc['totalCash'].dropna()
                            debt_data = df_filtered.loc['totalDebt'].dropna()
                            common_tickers = list(set(cash_data.index) & set(debt_data.index))
                            
                            if common_tickers:
                                fig5 = go.Figure()
                                
                                fig5.add_trace(go.Bar(
                                    name='Total Cash',
                                    x=common_tickers,
                                    y=[cash_data[t] / 1e9 for t in common_tickers],
                                    text=[f"${cash_data[t]/1e9:.2f}B" for t in common_tickers],
                                    textposition='outside',
                                    marker_color='lightgreen'
                                ))
                                
                                fig5.add_trace(go.Bar(
                                    name='Total Debt',
                                    x=common_tickers,
                                    y=[debt_data[t] / 1e9 for t in common_tickers],
                                    text=[f"${debt_data[t]/1e9:.2f}B" for t in common_tickers],
                                    textposition='outside',
                                    marker_color='lightcoral'
                                ))
                                
                                fig5.update_layout(
                                    title="🔴 LIVE Total Cash vs Total Debt (Billions $)",
                                    xaxis_title="Stock",
                                    yaxis_title="Amount (Billions $)",
                                    barmode='group',
                                    height=450
                                )
                                st.plotly_chart(fig5, use_container_width=True)
                        
                        # Chart 6: Debt-to-Equity Ratio (LIVE)
                        if 'debtToEquity' in df_filtered.index:
                            dte_data = df_filtered.loc['debtToEquity'].dropna()
                            
                            if len(dte_data) > 0:
                                colors = ['green' if x < 50 else 'orange' if x < 100 else 'red' for x in dte_data.values]
                                
                                fig6 = go.Figure(data=[
                                    go.Bar(
                                        x=dte_data.index,
                                        y=dte_data.values,
                                        text=[f"{x:.1f}" for x in dte_data.values],
                                        textposition='outside',
                                        marker_color=colors
                                    )
                                ])
                                
                                fig6.add_hline(y=100, line_dash="dash", line_color="red",
                                              annotation_text="High Leverage (100)")
                                fig6.add_hline(y=50, line_dash="dot", line_color="orange",
                                              annotation_text="Moderate (50)")
                                
                                fig6.update_layout(
                                    title="🔴 LIVE Debt-to-Equity Ratio",
                                    xaxis_title="Stock",
                                    yaxis_title="Debt/Equity Ratio",
                                    height=450
                                )
                                st.plotly_chart(fig6, use_container_width=True)
                                st.caption("🟢 Green: Healthy (<50) | 🟡 Orange: Moderate (50-100) | 🔴 Red: High Risk (>100)")
                        
                        # Chart 7: Liquidity Ratios (LIVE)
                        if 'currentRatio' in df_filtered.index and 'quickRatio' in df_filtered.index:
                            current_ratio = df_filtered.loc['currentRatio'].dropna()
                            quick_ratio = df_filtered.loc['quickRatio'].dropna()
                            common_tickers = list(set(current_ratio.index) & set(quick_ratio.index))
                            
                            if common_tickers:
                                fig7 = go.Figure()
                                
                                fig7.add_trace(go.Scatter(
                                    name='Current Ratio',
                                    x=common_tickers,
                                    y=[current_ratio[t] for t in common_tickers],
                                    mode='markers+lines',
                                    marker=dict(size=12, color='blue'),
                                    line=dict(width=2),
                                    text=[f"{current_ratio[t]:.2f}" for t in common_tickers],
                                    textposition='top center'
                                ))
                                
                                fig7.add_trace(go.Scatter(
                                    name='Quick Ratio',
                                    x=common_tickers,
                                    y=[quick_ratio[t] for t in common_tickers],
                                    mode='markers+lines',
                                    marker=dict(size=12, color='green'),
                                    line=dict(width=2),
                                    text=[f"{quick_ratio[t]:.2f}" for t in common_tickers],
                                    textposition='bottom center'
                                ))
                                
                                fig7.add_hline(y=1.0, line_dash="dash", line_color="red",
                                              annotation_text="Healthy Threshold (1.0)")
                                
                                fig7.update_layout(
                                    title="🔴 LIVE Liquidity Ratios",
                                    xaxis_title="Stock",
                                    yaxis_title="Ratio",
                                    height=450,
                                    hovermode='x unified'
                                )
                                st.plotly_chart(fig7, use_container_width=True)
                                st.caption("📖 Ratios > 1.0 indicate good short-term liquidity")
                        
                        # Chart 8: Free Cash Flow (LIVE)
                        if 'freeCashflow' in df_filtered.index:
                            fcf_data = df_filtered.loc['freeCashflow'].dropna()
                            
                            if len(fcf_data) > 0:
                                fig8 = go.Figure(data=[
                                    go.Bar(
                                        x=fcf_data.index,
                                        y=[x / 1e9 for x in fcf_data.values],
                                        text=[f"${x/1e9:.2f}B" for x in fcf_data.values],
                                        textposition='outside',
                                        marker_color=['lightgreen' if x > 0 else 'lightcoral' for x in fcf_data.values]
                                    )
                                ])
                                
                                fig8.update_layout(
                                    title="🔴 LIVE Free Cash Flow (Billions $)",
                                    xaxis_title="Stock",
                                    yaxis_title="FCF (Billions $)",
                                    height=450
                                )
                                st.plotly_chart(fig8, use_container_width=True)
                                st.caption("🟢 Green: Positive FCF (Good) | 🔴 Red: Negative FCF (Concerning)")
                        
                        # Chart 9: Cash Per Share (LIVE)
                        if 'totalCashPerShare' in df_filtered.index:
                            cash_ps = df_filtered.loc['totalCashPerShare'].dropna()
                            
                            if len(cash_ps) > 0:
                                fig9 = go.Figure(data=[
                                    go.Bar(
                                        x=cash_ps.index,
                                        y=cash_ps.values,
                                        text=[f"${x:.2f}" for x in cash_ps.values],
                                        textposition='outside',
                                        marker_color='lightseagreen'
                                    )
                                ])
                                
                                fig9.update_layout(
                                    title="🔴 LIVE Cash Per Share ($)",
                                    xaxis_title="Stock",
                                    yaxis_title="Cash Per Share ($)",
                                    height=400
                                )
                                st.plotly_chart(fig9, use_container_width=True)
                    
                    # ===== TAB 3: PROFITABILITY (LIVE) =====
                    with tab3:
                        st.subheader("📈 Profitability Metrics (LIVE)")
                        
                        # Chart 10: ROE vs ROA (LIVE)
                        if 'returnOnEquity' in df_filtered.index and 'returnOnAssets' in df_filtered.index:
                            roe_data = df_filtered.loc['returnOnEquity'].dropna()
                            roa_data = df_filtered.loc['returnOnAssets'].dropna()
                            common_tickers = list(set(roe_data.index) & set(roa_data.index))
                            
                            if common_tickers:
                                fig10 = go.Figure()
                                
                                fig10.add_trace(go.Bar(
                                    name='ROE',
                                    x=common_tickers,
                                    y=[roe_data[t] * 100 for t in common_tickers],
                                    text=[f"{roe_data[t]*100:.1f}%" for t in common_tickers],
                                    textposition='outside',
                                    marker_color='darkgreen'
                                ))
                                
                                fig10.add_trace(go.Bar(
                                    name='ROA',
                                    x=common_tickers,
                                    y=[roa_data[t] * 100 for t in common_tickers],
                                    text=[f"{roa_data[t]*100:.1f}%" for t in common_tickers],
                                    textposition='outside',
                                    marker_color='lightgreen'
                                ))
                                
                                fig10.update_layout(
                                    title="🔴 LIVE Return on Equity vs Return on Assets (%)",
                                    xaxis_title="Stock",
                                    yaxis_title="Return (%)",
                                    barmode='group',
                                    height=450
                                )
                                st.plotly_chart(fig10, use_container_width=True)
                                st.caption("💡 Higher is better - ROE shows profit relative to shareholder equity")
                        
                        # Chart 11: All Profit Margins (LIVE)
                        margin_metrics = ['grossMargins', 'ebitdaMargins', 'operatingMargins', 'profitMargins']
                        available_margins = [m for m in margin_metrics if m in df_filtered.index]
                        
                        if available_margins:
                            margin_names = {
                                'grossMargins': 'Gross Margin',
                                'ebitdaMargins': 'EBITDA Margin',
                                'operatingMargins': 'Operating Margin',
                                'profitMargins': 'Profit Margin'
                            }
                            
                            valid_tickers = df_filtered.columns
                            for m in available_margins:
                                valid_tickers = [t for t in valid_tickers if pd.notna(df_filtered.loc[m, t])]
                            
                            if valid_tickers:
                                fig11 = go.Figure()
                                
                                colors = ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D']
                                for i, margin in enumerate(available_margins):
                                    values = [df_filtered.loc[margin, t] * 100 for t in valid_tickers]
                                    fig11.add_trace(go.Bar(
                                        name=margin_names.get(margin, margin),
                                        x=valid_tickers,
                                        y=values,
                                        marker_color=colors[i % len(colors)]
                                    ))
                                
                                fig11.update_layout(
                                    title="🔴 LIVE Profit Margins Breakdown (%)",
                                    xaxis_title="Stock",
                                    yaxis_title="Margin (%)",
                                    barmode='group',
                                    height=500
                                )
                                st.plotly_chart(fig11, use_container_width=True)
                                st.caption("💡 Higher margins = More profitable operations")
                        
                        # Chart 12: EBITDA (LIVE)
                        if 'ebitda' in df_filtered.index:
                            ebitda_data = df_filtered.loc['ebitda'].dropna()
                            
                            if len(ebitda_data) > 0:
                                fig12 = go.Figure(data=[
                                    go.Bar(
                                        x=ebitda_data.index,
                                        y=[x / 1e9 for x in ebitda_data.values],
                                        text=[f"${x/1e9:.1f}B" for x in ebitda_data.values],
                                        textposition='outside',
                                        marker_color='mediumpurple'
                                    )
                                ])
                                
                                fig12.update_layout(
                                    title="🔴 LIVE EBITDA (Billions $)",
                                    xaxis_title="Stock",
                                    yaxis_title="EBITDA (Billions $)",
                                    height=450
                                )
                                st.plotly_chart(fig12, use_container_width=True)
                    
                    # ===== TAB 4: GROWTH & REVENUE (LIVE) =====
                    with tab4:
                        st.subheader("📊 Growth & Revenue Metrics (LIVE)")
                        
                        # Chart 13: Revenue Growth vs Earnings Growth (LIVE)
                        if 'revenueGrowth' in df_filtered.index and 'earningsGrowth' in df_filtered.index:
                            rev_growth = df_filtered.loc['revenueGrowth'].dropna()
                            earn_growth = df_filtered.loc['earningsGrowth'].dropna()
                            common_tickers = list(set(rev_growth.index) & set(earn_growth.index))
                            
                            if common_tickers:
                                fig13 = go.Figure()
                                
                                fig13.add_trace(go.Bar(
                                    name='Revenue Growth',
                                    x=common_tickers,
                                    y=[rev_growth[t] * 100 for t in common_tickers],
                                    text=[f"{rev_growth[t]*100:+.1f}%" for t in common_tickers],
                                    textposition='outside',
                                    marker_color='skyblue'
                                ))
                                
                                fig13.add_trace(go.Bar(
                                    name='Earnings Growth',
                                    x=common_tickers,
                                    y=[earn_growth[t] * 100 for t in common_tickers],
                                    text=[f"{earn_growth[t]*100:+.1f}%" for t in common_tickers],
                                    textposition='outside',
                                    marker_color='salmon'
                                ))
                                
                                fig13.add_hline(y=0, line_dash="solid", line_color="black", line_width=1)
                                
                                fig13.update_layout(
                                    title="🔴 LIVE Revenue Growth vs Earnings Growth (%)",
                                    xaxis_title="Stock",
                                    yaxis_title="Growth Rate (%)",
                                    barmode='group',
                                    height=450
                                )
                                st.plotly_chart(fig13, use_container_width=True)
                                st.caption("💡 Positive growth (above 0%) is favorable")
                        
                        # Chart 14: Total Revenue (LIVE)
                        if 'totalRevenue' in df_filtered.index:
                            revenue_data = df_filtered.loc['totalRevenue'].dropna()
                            
                            if len(revenue_data) > 0:
                                # Sort by revenue for better visualization
                                sorted_data = revenue_data.sort_values(ascending=False)
                                
                                fig14 = go.Figure(data=[
                                    go.Bar(
                                        x=sorted_data.index,
                                        y=[x / 1e9 for x in sorted_data.values],
                                        text=[f"${x/1e9:.1f}B" for x in sorted_data.values],
                                        textposition='outside',
                                        marker_color='mediumseagreen'
                                    )
                                ])
                                
                                fig14.update_layout(
                                    title="🔴 LIVE Total Revenue (Billions $) - Sorted",
                                    xaxis_title="Stock",
                                    yaxis_title="Revenue (Billions $)",
                                    height=450
                                )
                                st.plotly_chart(fig14, use_container_width=True)
                        
                        # Chart 15: Operating Cash Flow (LIVE)
                        if 'operatingCashflow' in df_filtered.index:
                            ocf_data = df_filtered.loc['operatingCashflow'].dropna()
                            
                            if len(ocf_data) > 0:
                                fig15 = go.Figure(data=[
                                    go.Bar(
                                        x=ocf_data.index,
                                        y=[x / 1e9 for x in ocf_data.values],
                                        text=[f"${x/1e9:.1f}B" for x in ocf_data.values],
                                        textposition='outside',
                                        marker_color='dodgerblue'
                                    )
                                ])
                                
                                fig15.update_layout(
                                    title="🔴 LIVE Operating Cash Flow (Billions $)",
                                    xaxis_title="Stock",
                                    yaxis_title="OCF (Billions $)",
                                    height=450
                                )
                                st.plotly_chart(fig15, use_container_width=True)
                        
                        # Chart 16: Gross Profits (LIVE)
                        if 'grossProfits' in df_filtered.index:
                            gp_data = df_filtered.loc['grossProfits'].dropna()
                            
                            if len(gp_data) > 0:
                                fig16 = go.Figure(data=[
                                    go.Bar(
                                        x=gp_data.index,
                                        y=[x / 1e9 for x in gp_data.values],
                                        text=[f"${x/1e9:.1f}B" for x in gp_data.values],
                                        textposition='outside',
                                        marker_color='gold'
                                    )
                                ])
                                
                                fig16.update_layout(
                                    title="🔴 LIVE Gross Profits (Billions $)",
                                    xaxis_title="Stock",
                                    yaxis_title="Gross Profit (Billions $)",
                                    height=450
                                )
                                st.plotly_chart(fig16, use_container_width=True)
                        
                        # Chart 17: Revenue Per Share (LIVE)
                        if 'revenuePerShare' in df_filtered.index:
                            rps_data = df_filtered.loc['revenuePerShare'].dropna()
                            
                            if len(rps_data) > 0:
                                fig17 = go.Figure(data=[
                                    go.Bar(
                                        x=rps_data.index,
                                        y=rps_data.values,
                                        text=[f"${x:.2f}" for x in rps_data.values],
                                        textposition='outside',
                                        marker_color='teal'
                                    )
                                ])
                                
                                fig17.update_layout(
                                    title="🔴 LIVE Revenue Per Share ($)",
                                    xaxis_title="Stock",
                                    yaxis_title="Revenue Per Share ($)",
                                    height=400
                                )
                                st.plotly_chart(fig17, use_container_width=True)
                    
                    # ===== TAB 5: ANALYST RATINGS (LIVE) =====
                    with tab5:
                        st.subheader("🎯 Analyst Ratings (LIVE)")
                        
                        # Chart 18: Recommendation Mean (LIVE)
                        if 'recommendationMean' in df_filtered.index:
                            rec_data = df_filtered.loc['recommendationMean'].dropna()
                            
                            if len(rec_data) > 0:
                                colors = []
                                for val in rec_data.values:
                                    if val <= 1.5:
                                        colors.append('darkgreen')
                                    elif val <= 2.5:
                                        colors.append('lightgreen')
                                    elif val <= 3.5:
                                        colors.append('yellow')
                                    elif val <= 4.5:
                                        colors.append('orange')
                                    else:
                                        colors.append('red')
                                
                                fig18 = go.Figure(data=[
                                    go.Bar(
                                        x=rec_data.index,
                                        y=rec_data.values,
                                        text=[f"{x:.2f}" for x in rec_data.values],
                                        textposition='outside',
                                        marker_color=colors
                                    )
                                ])
                                
                                fig18.add_hline(y=1.5, line_dash="dot", line_color="green",
                                               annotation_text="Strong Buy (≤1.5)")
                                fig18.add_hline(y=2.5, line_dash="dot", line_color="blue",
                                               annotation_text="Buy/Hold (≤2.5)")
                                
                                fig18.update_layout(
                                    title="🔴 LIVE Analyst Recommendation (1=Strong Buy, 5=Sell)",
                                    xaxis_title="Stock",
                                    yaxis_title="Recommendation Score",
                                    yaxis_range=[0, 5.5],
                                    height=450
                                )
                                st.plotly_chart(fig18, use_container_width=True)
                                st.caption("🟢 1-1.5: Strong Buy | 🟢 1.5-2.5: Buy | 🟡 2.5-3.5: Hold | 🔴 3.5-5: Sell")
                        

                        # Chart 19: Number of Analysts (LIVE)
                        if 'numberOfAnalystOpinions' in df_filtered.index:
                            analyst_count = df_filtered.loc['numberOfAnalystOpinions'].dropna()
                            
                            if len(analyst_count) > 0:
                                fig19 = go.Figure(data=[
                                    go.Bar(
                                        x=analyst_count.index,
                                        y=analyst_count.values,
                                        text=analyst_count.values.astype(int),
                                        textposition='outside',
                                        marker_color='mediumpurple'
                                    )
                                ])
                                
                                fig19.update_layout(
                                    title="🔴 LIVE Number of Analyst Opinions",
                                    xaxis_title="Stock",
                                    yaxis_title="Number of Analysts",
                                    height=450
                                )
                                st.plotly_chart(fig19, use_container_width=True)
                                st.caption("💡 More analysts = More market coverage and institutional interest")
                    
                    st.markdown("---")
                    st.info("🔴 **All data is LIVE from Yahoo Finance** - Click 'Refresh Data' button at the top to get the latest values")
                    
                else:
                    st.error(f"Error: {response.status_code} - {response.text}")
                    
            except Exception as e:
                st.error(f"Failed to fetch LIVE data: {str(e)}")
                st.exception(e)


# ==================== PAGE 3: K-Means Clustering ====================
elif page == "K-Means Clustering Analysis":
    st.title("🎯 K-Means Clustering Analysis")
    st.markdown("""
    **Peter Lynch Investment Strategy: Value-Quality Clustering**
    
    Identifies:
    - **Long Stocks**: Best value + quality
    - **Short Stocks**: Worst value + quality
    """)
    
    if not st.session_state.stock_list:
        st.warning("⚠️ No stocks selected.")
    elif len(st.session_state.stock_list) < 4:
        st.warning("⚠️ Need at least 4 stocks.")
    elif len(st.session_state.stock_list) > 30:
        st.error(f"⚠️ You have {len(st.session_state.stock_list)} stocks. K-Means limited to 30 stocks for performance. Please remove {len(st.session_state.stock_list) - 30} stocks.")
    else:
        st.info(f"📊 Ready to analyze {len(st.session_state.stock_list)} stocks")
        
        if st.button("🔄 Run K-Means Clustering", type="primary", use_container_width=True):
            with st.spinner(f"🎯 Analyzing {len(st.session_state.stock_list)} stocks... (may take 30-60 seconds)"):
                try:
                    response = requests.post(
                        f"{API_URL}/kmeans_analysis",
                        json={"tickers": st.session_state.stock_list},
                        timeout=120  # Increased timeout
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        st.success("✅ Analysis Complete!")
                        st.markdown("---")
                        
                        # Recommendations
                        st.header("📋 Stock Recommendations")
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.subheader("🟢 Long Recommendations")
                            st.markdown("**Buy (Best cluster)**")
                            if data['long_stocks']:
                                for stock in data['long_stocks']:
                                    st.success(f"✓ **{stock}** - LONG")
                                st.caption(f"Total: {len(data['long_stocks'])} stocks")
                            else:
                                st.info("No recommendations")
                        
                        with col2:
                            st.subheader("🔴 Short Recommendations")
                            st.markdown("**Avoid/Sell (Worst cluster)**")
                            if data['short_stocks']:
                                for stock in data['short_stocks']:
                                    st.error(f"✗ **{stock}** - SHORT")
                                st.caption(f"Total: {len(data['short_stocks'])} stocks")
                            else:
                                st.info("No recommendations")
                        
                        st.markdown("---")
                        
                        # Scatter plot
                        st.header("📊 Value-Quality Scatter Plot")
                        
                        scatter_df = pd.DataFrame(data['scatter_data'])
                        
                        fig = px.scatter(
                            scatter_df,
                            x='value',
                            y='quality',
                            color='cluster',
                            text='ticker',
                            title='Stock Clustering',
                            color_continuous_scale='viridis',
                            height=600
                        )
                        
                        fig.update_traces(
                            textposition='top center',
                            marker=dict(size=15, line=dict(width=2, color='white'))
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                        
                        st.caption("📖 Top-right: Best (LONG) | Bottom-left: Worst (SHORT)")
                        
                        st.markdown("---")
                        
                        # Cluster details
                        st.header("📋 Cluster Details")
                        
                        for cluster_info in data['clusters']:
                            is_long = set(cluster_info['stocks']) == set(data['long_stocks'])
                            is_short = set(cluster_info['stocks']) == set(data['short_stocks'])
                            
                            if is_long:
                                title = f"🟢 Cluster {cluster_info['cluster_id']}: {', '.join(cluster_info['stocks'])} - **LONG**"
                            elif is_short:
                                title = f"🔴 Cluster {cluster_info['cluster_id']}: {', '.join(cluster_info['stocks'])} - **SHORT**"
                            else:
                                title = f"🟡 Cluster {cluster_info['cluster_id']}: {', '.join(cluster_info['stocks'])}"
                            
                            with st.expander(title, expanded=is_long or is_short):
                                col1, col2, col3 = st.columns(3)
                                col1.metric("Stocks", cluster_info['stock_count'])
                                col2.metric("Value", f"{cluster_info['mean_value']:.3f}")
                                col3.metric("Quality", f"{cluster_info['mean_quality']:.3f}")
                                
                                if is_long:
                                    st.success("✅ Best cluster - Consider LONG positions")
                                elif is_short:
                                    st.error("❌ Weakest cluster - Consider avoiding")
                        
                        st.markdown("---")
                        st.header("🔧 Analysis Details")
                        st.markdown(f"- **Stocks**: {len(st.session_state.stock_list)}")
                        st.markdown(f"- **Clusters**: {data['n_clusters']}")
                        st.markdown(f"- **Features**: {len(data['features_used'])}")
                        
                    else:
                        st.error(f"Error {response.status_code}: {response.text}")
                        st.markdown("**Troubleshooting:**")
                        st.markdown("- Try with fewer stocks (10-20)")
                        st.markdown("- Check your internet connection")
                        st.markdown("- Wait a moment and try again")
                        
                except requests.exceptions.Timeout:
                    st.error("⏱️ Request timed out. Try these solutions:")
                    st.markdown("1. **Reduce the number of stocks** - Try with 10-20 stocks first")
                    st.markdown("2. **Use 'Tech Giants' preset** - Only 8 stocks, loads quickly")
                    st.markdown("3. **Try again** - Yahoo Finance API may be temporarily slow")
                except Exception as e:
                    st.error(f"Failed: {str(e)}")
                    st.exception(e)

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("📈 **Peter Lynch Trading Assistant**")
st.sidebar.caption("🔴 LIVE DATA - v2.0")