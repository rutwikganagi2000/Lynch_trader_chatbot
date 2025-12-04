# Lynch Trader Chatbot

This project is a web-based financial assistant inspired by the investment philosophy of Peter Lynch. It combines a Retrieval-Augmented Generation (RAG) chatbot with a real-time financial dashboard to help users analyze stocks.

The application allows users to "talk" to a Peter Lynch persona to get investment advice, view detailed financial data for a customizable portfolio of stocks, and perform K-Means clustering to categorize stocks based on Lynch's own classifications (e.g., "Fast Growers", "Stalwarts").

## Features

- **Chat with Lynch**: An interactive chatbot that answers investment questions based on Peter Lynch's principles. The knowledge base is built from a curated Q&A set.
- **Financial Dashboard**: A comprehensive dashboard displaying key financial metrics, company information, and stock performance charts for a user-defined list of stocks.
- **K-Means Clustering Analysis**: A tool that groups stocks into clusters using financial data, helping to identify stocks that fit into categories like "Slow Growers," "Stalwarts," "Fast Growers," etc.
- **Real-Time Data**: Fetches live financial data from Yahoo Finance.
- **Customizable Portfolio**: Easily add or remove stocks from your portfolio for analysis.

## Technology Stack

- **Frontend**: [Streamlit](https://streamlit.io/)
- **Backend**: [FastAPI](https://fastapi.tiangolo.com/)
- **Data & ML**:
    - [Pandas](https://pandas.pydata.org/) for data manipulation.
    - [Scikit-learn](https://scikit-learn.org/) for K-Means clustering.
    - [SentenceTransformers](https://www.sbert.net/) for creating text embeddings.
    - [ChromaDB](https://www.trychroma.com/) as the vector store for the RAG chatbot.
- **Data Source**: [yahoo_fin](https://theautomatic.net/yahoo_fin-documentation/) and [yfinance](https://pypi.org/project/yfinance/) for stock data.

## Project Structure

```
├── backend/
│   └── app/
│       └── main.py         # FastAPI backend logic
├── frontend/
│   └── app.py              # Streamlit frontend application
├── features/
│   ├── chunk_embedd.py     # Logic for text embedding and ChromaDB querying
│   └── download_models.py  # Script to download the embedding model
├── models/
│   └── ...                 # Stores the downloaded SentenceTransformer model
├── chromadb_peter_lynch/
│   └── ...                 # ChromaDB vector store
├── PeterLynch_Assignment.html # Source material for the chatbot
├── q_a_set.csv             # Curated Q&A for the chatbot's knowledge base
└── requirements.txt        # Python dependencies
```

## Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd Lynch_trader_chatbot
    ```

2.  **Install dependencies:**
    Make sure you have Python 3.8+ installed.
    ```bash
    pip install -r requirements.txt
    ```

3.  **Download the embedding model:**
    Run the script to download the SentenceTransformer model.
    ```bash
    python features/download_models.py
    ```

4.  **Prepare the knowledge base (if needed):**
    The chatbot uses the data in `chromadb_peter_lynch/`. If this is empty or you want to rebuild it, you would need to run the embedding process. (Note: A script for this is not explicitly provided in the file list but would be part of the `features/chunk_embedd.py` workflow).

## How to Run

1.  **Start the backend server:**
    Open a terminal and run:
    ```bash
    uvicorn backend.app.main:app --reload
    ```
    The backend will be available at `http://localhost:8000`.

2.  **Start the frontend application:**
    Open a second terminal and run:
    ```bash
    streamlit run frontend/app.py
    ```
    The application will open in your web browser at `http://localhost:8501`.
