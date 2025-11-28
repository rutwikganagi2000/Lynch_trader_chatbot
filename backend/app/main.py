import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
load_dotenv()
from features.chunk_embedd import generate_answer, query_chromadb

class QueryRequest(BaseModel):
    query: str
    
app = FastAPI()

# client = OpenAI()

@app.get("/")
def read_root():
    return {"message": "Peter Lynch Chatbot API is running."}

@app.post("/chatbot_response")
def chatbot_response(user_input: QueryRequest) -> dict:
    print("Received query:", user_input.query)
    user_query = user_input.query
    try:
        retrieved_chunks = query_chromadb(user_query, top_k=3)
        print(f"Retrieved {len(retrieved_chunks)} relevant chunks.")
        print(f"Chunks type: {type(retrieved_chunks)}")
        print(f"First chunk (if exists): {retrieved_chunks[0] if retrieved_chunks else 'None'}")

        answer = generate_answer(user_query, retrieved_chunks)
        print("Generated answer successfully.")
        
        return {
            "answer": answer,
            "sources": retrieved_chunks
        }
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Error details:\n{error_details}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")
    
    