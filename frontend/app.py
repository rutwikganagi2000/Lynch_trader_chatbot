import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px


API_URL = "http://localhost:8000"  # Replace with your backend API URL

# Page configuration
st.set_page_config(
    page_title="Trading Assistant",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session states
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'stock_list' not in st.session_state:
    st.session_state.stock_list = ['AAPL', 'MSFT', 'GOOGL']  # Default stocks

# Sidebar Navigation
st.sidebar.title("🧭 Navigation")
page = st.sidebar.radio("Go to", ["Talk with Lynch", "Stock Analysis"])

st.sidebar.markdown("---")
st.sidebar.info("💡 **Tip**: Use the chatbot for trading insights and stock analysis for visualizations.")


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


# ==================== PAGE 2: Stock Analysis ====================
elif page == "Stock Analysis":
    st.title("📊 Stock Analysis Dashboard")
    
    # Stock Management Section
    st.sidebar.markdown("---")
    st.sidebar.subheader("📋 Manage Stocks")
    
    # Add stock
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
    
    # Delete stock
    st.sidebar.markdown("**Current Stocks:**")
    stocks_to_delete = []
    for ticker in st.session_state.stock_list:
        col1, col2 = st.sidebar.columns([3, 1])
        col1.write(f"• {ticker}")
        if col2.button("❌", key=f"delete_{ticker}"):
            stocks_to_delete.append(ticker)
    
    # Remove deleted stocks
    for ticker in stocks_to_delete:
        st.session_state.stock_list.remove(ticker)
        st.rerun()
    
    # Main content
    if not st.session_state.stock_list:
        st.warning("No stocks selected. Add some stocks from the sidebar!")
    else:
        # Stock selector
        selected_stock = st.selectbox(
            "Select Stock for Detailed Analysis",
            st.session_state.stock_list
        )
        
        st.markdown("---")
        
        # Layout with tabs
        tab1, tab2, tab3 = st.tabs(["📈 Price Chart", "📊 Performance Metrics", "🔍 Comparison"])
        
        with tab1:
            st.subheader(f"{selected_stock} - Price Chart")
            
            # Placeholder for price chart
            # In production, fetch real data from your backend
            dates = pd.date_range(start='2024-01-01', end='2024-11-22', freq='D')
            import numpy as np
            prices = np.cumsum(np.random.randn(len(dates))) + 100
            
            df_price = pd.DataFrame({
                'Date': dates,
                'Price': prices
            })
            
            fig_price = go.Figure()
            fig_price.add_trace(go.Scatter(
                x=df_price['Date'],
                y=df_price['Price'],
                mode='lines',
                name='Price',
                line=dict(color='#1f77b4', width=2)
            ))
            
            fig_price.update_layout(
                title=f"{selected_stock} Price Trend",
                xaxis_title="Date",
                yaxis_title="Price ($)",
                hovermode='x unified',
                height=400
            )
            
            st.plotly_chart(fig_price, use_container_width=True)
            
            # Volume chart
            volume = np.random.randint(1000000, 5000000, len(dates))
            df_volume = pd.DataFrame({
                'Date': dates,
                'Volume': volume
            })
            
            fig_volume = go.Figure()
            fig_volume.add_trace(go.Bar(
                x=df_volume['Date'],
                y=df_volume['Volume'],
                name='Volume',
                marker_color='lightblue'
            ))
            
            fig_volume.update_layout(
                title="Trading Volume",
                xaxis_title="Date",
                yaxis_title="Volume",
                height=300
            )
            
            st.plotly_chart(fig_volume, use_container_width=True)
        
        with tab2:
            st.subheader(f"{selected_stock} - Performance Metrics")
            
            # Metrics cards
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    label="Current Price",
                    value="$152.34",
                    delta="2.5%"
                )
            
            with col2:
                st.metric(
                    label="Market Cap",
                    value="$2.4T",
                    delta="1.2%"
                )
            
            with col3:
                st.metric(
                    label="P/E Ratio",
                    value="28.5",
                    delta="-0.3"
                )
            
            with col4:
                st.metric(
                    label="52W High",
                    value="$198.23",
                    delta=None
                )
            
            st.markdown("---")
            
            # Technical indicators
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**📉 Technical Indicators**")
                indicators_df = pd.DataFrame({
                    'Indicator': ['RSI (14)', 'MACD', 'SMA (50)', 'SMA (200)'],
                    'Value': ['62.5', '1.23', '$148.50', '$145.20'],
                    'Signal': ['Neutral', 'Bullish', 'Above', 'Above']
                })
                st.dataframe(indicators_df, hide_index=True, use_container_width=True)
            
            with col2:
                st.markdown("**💰 Fundamental Ratios**")
                fundamentals_df = pd.DataFrame({
                    'Metric': ['ROE', 'Debt/Equity', 'Quick Ratio', 'Profit Margin'],
                    'Value': ['28.5%', '1.2', '0.95', '21.3%']
                })
                st.dataframe(fundamentals_df, hide_index=True, use_container_width=True)
        
        with tab3:
            st.subheader("Stock Comparison")
            
            # Multi-select for comparison
            comparison_stocks = st.multiselect(
                "Select stocks to compare",
                st.session_state.stock_list,
                default=st.session_state.stock_list[:3]
            )
            
            if comparison_stocks:
                # Comparison chart
                dates = pd.date_range(start='2024-01-01', end='2024-11-22', freq='D')
                
                fig_comparison = go.Figure()
                
                for ticker in comparison_stocks:
                    # Placeholder normalized prices
                    normalized_price = np.cumsum(np.random.randn(len(dates)) * 0.5) + 100
                    
                    fig_comparison.add_trace(go.Scatter(
                        x=dates,
                        y=normalized_price,
                        mode='lines',
                        name=ticker,
                        line=dict(width=2)
                    ))
                
                fig_comparison.update_layout(
                    title="Normalized Price Comparison (Base = 100)",
                    xaxis_title="Date",
                    yaxis_title="Normalized Price",
                    hovermode='x unified',
                    height=500
                )
                
                st.plotly_chart(fig_comparison, use_container_width=True)
                
                # Performance comparison table
                st.markdown("**Performance Summary**")
                comparison_data = {
                    'Ticker': comparison_stocks,
                    'YTD Return': [f"{np.random.uniform(-10, 30):.2f}%" for _ in comparison_stocks],
                    '1M Return': [f"{np.random.uniform(-5, 10):.2f}%" for _ in comparison_stocks],
                    'Volatility': [f"{np.random.uniform(15, 40):.2f}%" for _ in comparison_stocks],
                    'Beta': [f"{np.random.uniform(0.8, 1.5):.2f}" for _ in comparison_stocks]
                }
                comparison_df = pd.DataFrame(comparison_data)
                st.dataframe(comparison_df, hide_index=True, use_container_width=True)
            else:
                st.info("Select at least one stock to compare")


# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("📈 **Trading Assistant** v1.0")
st.sidebar.markdown("Built with Streamlit")