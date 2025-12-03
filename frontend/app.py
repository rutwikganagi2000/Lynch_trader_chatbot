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

# Sidebar Navigation
st.sidebar.title("🧭 Navigation")
page = st.sidebar.radio(
    "Go to", 
    ["Talk with Lynch", "Financial Dashboard"]
)

st.sidebar.markdown("---")
st.sidebar.info("💡 **Peter Lynch Investment System**\n\n🔴 LIVE DATA from Yahoo Finance")

# Stock Management in Sidebar
st.sidebar.markdown("---")
st.sidebar.subheader("📋 Manage Stocks")

with st.sidebar.form("add_stock_form"):
    new_ticker = st.text_input("Add Stock Ticker", placeholder="e.g., TSLA").upper()
    add_button = st.form_submit_button("➕ Add Stock")
    
    if add_button and new_ticker:
        if new_ticker not in st.session_state.stock_list:
            st.session_state.stock_list.append(new_ticker)
            st.success(f"Added {new_ticker}!")
            st.rerun()
        else:
            st.warning(f"{new_ticker} already in the list!")

# Display and manage current stocks
st.sidebar.markdown("**Current Stocks:**")
st.sidebar.caption(f"Total: {len(st.session_state.stock_list)} stocks")

display_count = min(10, len(st.session_state.stock_list))
for ticker in st.session_state.stock_list[:display_count]:
    col1, col2 = st.sidebar.columns([3, 1])
    col1.write(f"• {ticker}")
    if col2.button("❌", key=f"delete_{ticker}"):
        st.session_state.stock_list.remove(ticker)
        st.rerun()

if len(st.session_state.stock_list) > 10:
    st.sidebar.caption(f"...and {len(st.session_state.stock_list) - 10} more stocks")

if st.sidebar.button("🗑️ Clear All Stocks"):
    st.session_state.stock_list = []
    st.rerun()

if st.sidebar.button("🔄 Reset to Dow Jones"):
    try:
        response = requests.get(f"{API_URL}/dow_jones_stocks", timeout=5)
        if response.status_code == 200:
            result = response.json()
            st.session_state.stock_list = result['stocks']
            # Show success message based on source
            if result.get('source') == 'yahoo_fin API':
                st.sidebar.success(f"✅ Loaded {result['count']} Dow Jones stocks from API")
            else:
                st.sidebar.info(f"✅ Loaded {result['count']} default Dow Jones stocks")
            st.rerun()
    except Exception as e:
        st.sidebar.error(f"Connection error: {str(e)}")


# ==================== PAGE 1: Talk with Lynch ====================
if page == "Talk with Lynch":
    st.title("💬 Talk with Lynch")
    st.markdown("Ask me anything about trading, technical analysis, or investment strategies!")
    
    # Display chat history
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.chat_history:
            if message['role'] == 'user':
                st.chat_message("user").write(message['content'])
            else:
                st.chat_message("assistant").write(message['content'])
    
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
        with st.spinner("Thinking..."):
            try:
                response = requests.post(
                    f"{API_URL}/chatbot_response",
                    json={"query": user_query},
                    timeout=30
                )
                
                if response.status_code == 200:
                    bot_response = response.json().get('answer', 'No response received.')
                else:
                    bot_response = f"Error: {response.status_code} - {response.text}"
                    
            except requests.exceptions.RequestException as e:
                bot_response = f"Connection error: {str(e)}"
        
        # Add bot response to chat history
        st.session_state.chat_history.append({
            'role': 'assistant',
            'content': bot_response
        })
        
        # Display bot response
        st.chat_message("assistant").write(bot_response)
    
    # Clear chat button
    if st.button("🗑️ Clear Chat History"):
        st.session_state.chat_history = []
        st.rerun()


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
        st.warning("⚠️ No stocks selected. Please add stocks from the sidebar.")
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
                    
                    # ===== LIVE DATA TABLE =====
                    st.subheader("📋 Live Financial Data Table")
                    st.caption("🔴 Real-time data from Yahoo Finance - Updates every time you refresh")
                    
                    df_display = df.T  # Transpose: stocks as rows, metrics as columns
                    
                    # Display with scrolling
                    st.dataframe(
                        df_display,
                        use_container_width=True,
                        height=600
                    )
                    
                    csv = df_display.to_csv()
                    st.download_button(
                        label="📥 Download LIVE Data as CSV",
                        data=csv,
                        file_name=f"live_financial_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
                    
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
                        if 'currentPrice' in df.index:
                            price_data = df.loc['currentPrice'].dropna()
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
                        if all(x in df.index for x in ['targetHighPrice', 'targetMeanPrice', 'targetLowPrice', 'currentPrice']):
                            tickers_with_targets = df.columns[df.loc['targetMeanPrice'].notna()].tolist()
                            
                            if tickers_with_targets:
                                fig2 = go.Figure()
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df.loc['targetHighPrice'][tickers_with_targets],
                                    mode='markers',
                                    name='Target High',
                                    marker=dict(size=12, symbol='triangle-up', color='green')
                                ))
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df.loc['targetMeanPrice'][tickers_with_targets],
                                    mode='markers+lines',
                                    name='Target Mean',
                                    marker=dict(size=14, color='orange'),
                                    line=dict(width=2, dash='dot')
                                ))
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df.loc['targetLowPrice'][tickers_with_targets],
                                    mode='markers',
                                    name='Target Low',
                                    marker=dict(size=12, symbol='triangle-down', color='red')
                                ))
                                
                                fig2.add_trace(go.Scatter(
                                    x=tickers_with_targets,
                                    y=df.loc['currentPrice'][tickers_with_targets],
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
                        if 'targetMedianPrice' in df.index and 'currentPrice' in df.index:
                            valid_tickers = df.columns[(df.loc['targetMedianPrice'].notna()) & (df.loc['currentPrice'].notna())].tolist()
                            
                            if valid_tickers:
                                fig3 = go.Figure()
                                
                                fig3.add_trace(go.Bar(
                                    name='Target Median',
                                    x=valid_tickers,
                                    y=df.loc['targetMedianPrice'][valid_tickers],
                                    marker_color='lightcoral'
                                ))
                                
                                fig3.add_trace(go.Bar(
                                    name='Current Price (LIVE)',
                                    x=valid_tickers,
                                    y=df.loc['currentPrice'][valid_tickers],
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
                                    current = df.loc['currentPrice', ticker]
                                    target = df.loc['targetMedianPrice', ticker]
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
                        if 'totalCash' in df.index and 'totalDebt' in df.index:
                            cash_data = df.loc['totalCash'].dropna()
                            debt_data = df.loc['totalDebt'].dropna()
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
                        if 'debtToEquity' in df.index:
                            dte_data = df.loc['debtToEquity'].dropna()
                            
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
                        if 'currentRatio' in df.index and 'quickRatio' in df.index:
                            current_ratio = df.loc['currentRatio'].dropna()
                            quick_ratio = df.loc['quickRatio'].dropna()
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
                        if 'freeCashflow' in df.index:
                            fcf_data = df.loc['freeCashflow'].dropna()
                            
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
                        if 'totalCashPerShare' in df.index:
                            cash_ps = df.loc['totalCashPerShare'].dropna()
                            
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
                        if 'returnOnEquity' in df.index and 'returnOnAssets' in df.index:
                            roe_data = df.loc['returnOnEquity'].dropna()
                            roa_data = df.loc['returnOnAssets'].dropna()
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
                        available_margins = [m for m in margin_metrics if m in df.index]
                        
                        if available_margins:
                            margin_names = {
                                'grossMargins': 'Gross Margin',
                                'ebitdaMargins': 'EBITDA Margin',
                                'operatingMargins': 'Operating Margin',
                                'profitMargins': 'Profit Margin'
                            }
                            
                            valid_tickers = df.columns
                            for m in available_margins:
                                valid_tickers = [t for t in valid_tickers if pd.notna(df.loc[m, t])]
                            
                            if valid_tickers:
                                fig11 = go.Figure()
                                
                                colors = ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D']
                                for i, margin in enumerate(available_margins):
                                    values = [df.loc[margin, t] * 100 for t in valid_tickers]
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
                        if 'ebitda' in df.index:
                            ebitda_data = df.loc['ebitda'].dropna()
                            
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
                        if 'revenueGrowth' in df.index and 'earningsGrowth' in df.index:
                            rev_growth = df.loc['revenueGrowth'].dropna()
                            earn_growth = df.loc['earningsGrowth'].dropna()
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
                        if 'totalRevenue' in df.index:
                            revenue_data = df.loc['totalRevenue'].dropna()
                            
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
                        if 'operatingCashflow' in df.index:
                            ocf_data = df.loc['operatingCashflow'].dropna()
                            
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
                        if 'grossProfits' in df.index:
                            gp_data = df.loc['grossProfits'].dropna()
                            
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
                        if 'revenuePerShare' in df.index:
                            rps_data = df.loc['revenuePerShare'].dropna()
                            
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
                        if 'recommendationMean' in df.index:
                            rec_data = df.loc['recommendationMean'].dropna()
                            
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
                        if 'numberOfAnalystOpinions' in df.index:
                            analyst_count = df.loc['numberOfAnalystOpinions'].dropna()
                            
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


# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("📈 **Peter Lynch Trading Assistant**")
st.sidebar.caption("🔴 LIVE DATA - v2.0")