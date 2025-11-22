from sentence_transformers import SentenceTransformer
from sentence_transformers import util
import pandas as pd
import numpy as np



def get_model():
    return SentenceTransformer('sentence-transformers/paraphrase-MiniLM-L6-v2')


def create_embeddings():# Load Q&A dataset
    df = pd.read_csv('q_a_set.csv')

    # Create enriched chunks for embedding
    def create_chunk(row):
        return f"Domain: {row['labels']} | Question: {row['questions']} | Answer: {row['answers']}"

    df['chunk'] = df.apply(create_chunk, axis=1)

    chunk_list = df['chunk'].tolist()

    model = get_model()

    # Embed all chunks
    chunk_embeddings = model.encode(
        chunk_list,
        batch_size=8,
        show_progress_bar=True,
        convert_to_tensor=True
    )
    return df, chunk_embeddings



def retrieve_relevant_chunks(user_query, top_k=5):
    # Embed user query
    model = get_model()

    query_embedding = model.encode(user_query, convert_to_tensor=True)
    
    df, chunk_embeddings = create_embeddings()
    # Find top-k similar chunks
    cosine_scores = util.cos_sim(query_embedding, chunk_embeddings)[0]
    top_indices = cosine_scores.argsort(descending=True)[:top_k]
    
    # Return relevant chunks
    results = []
    top_indices = top_indices.tolist() # Converting from tensor to list

    for idx in top_indices:
        results.append({
            'domain': df.iloc[idx]['labels'],
            'question': df.iloc[idx]['questions'],
            'answer': df.iloc[idx]['answers'],
            'chunk': df.iloc[idx]['chunk'],
            'score': cosine_scores[idx].item()
        })
    
    return results


def generate_answer(user_query, retrieved_chunks):
    # Build context from retrieved chunks
    context = "\n\n".join([
        f"[Domain: {c['domain']}]\nQ: {c['question']}\nA: {c['answer']}"
        for c in retrieved_chunks
    ])
    
    # Create prompt for LLM
    prompt = f"""You are a trading assistant. Use the following information to answer the user's question.

Context:
{context}

User Question: {user_query}

Answer: Provide a clear, accurate answer based on the context above."""
    
    # Send to your LLM (OpenAI, Claude, etc.)
    # response = llm.generate(prompt)
    
    return prompt  # or the actual LLM response