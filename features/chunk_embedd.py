from sentence_transformers import SentenceTransformer
from sentence_transformers import util
import pandas as pd
import numpy as np
import chromadb

from openai import OpenAI
import os
from dotenv import load_dotenv
load_dotenv()

client = OpenAI()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

TEMP_DIR = 'chromadb_peter_lynch'

def get_model():
    return SentenceTransformer('sentence-transformers/paraphrase-MiniLM-L6-v2')

def tracking_fun():
    while i < 1000:
        i += 1
        yield i

def create_embeddings():# Load Q&A dataset
    print(f"Loading Q&A dataset for batch {tracking_fun()}...")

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
    return df, chunk_list, chunk_embeddings


def create_chromadb(chunks, temp_dir=TEMP_DIR):
    print("Creating ChromaDB and inserting embeddings...")
    if temp_dir is None:
        chroma_client = chromadb.Client()
    else:
        chroma_client = chromadb.PersistentClient(path=TEMP_DIR)
    collection_doc_sem = chroma_client.get_or_create_collection(name="peter_lynch")
    df, chunks, chunk_embeddings = create_embeddings()

    embeddings_list = chunk_embeddings.cpu().numpy().tolist() # Convert to list

    ids = [str(i) for i in range(len(chunks))]
    collection_doc_sem.upsert(
            ids=ids,
            embeddings=embeddings_list,
            documents=chunks
        )
        

def query_chromadb(user_query, top_k=5):
    chroma_client = chromadb.PersistentClient(path=TEMP_DIR)
    collection = chroma_client.get_collection(f"peter_lynch")

    model = get_model()
    query_embedding = model.encode(user_query, convert_to_tensor=True)
    query_embedding = query_embedding.cpu().numpy().tolist()

    # where_filter = {
    #             "$and": [
    #                 {"quarter": {"$in": quarter}},
    #                 {"year": {"$eq": year}}
    #             ]
    #         }

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
    )       
    return results["documents"]


# def retrieve_relevant_chunks(user_query, top_k=5):
#     # Embed user query
#     model = get_model()

#     query_embedding = model.encode(user_query, convert_to_tensor=True)
    
#     df, chunk_embeddings = create_embeddings()
#     # Find top-k similar chunks
#     cosine_scores = util.cos_sim(query_embedding, chunk_embeddings)[0]
#     top_indices = cosine_scores.argsort(descending=True)[:top_k]
    
#     # Return relevant chunks
#     results = []
#     top_indices = top_indices.tolist() # Converting from tensor to list

#     for idx in top_indices:
#         results.append({
#             'domain': df.iloc[idx]['labels'],
#             'question': df.iloc[idx]['questions'],
#             'answer': df.iloc[idx]['answers'],
#             'chunk': df.iloc[idx]['chunk'],
#             'score': cosine_scores[idx].item()
#         })
    
#     return results


def generate_answer(user_query, retrieved_chunks):
# Build context from retrieved chunks
    if retrieved_chunks and isinstance(retrieved_chunks[0], list):
        retrieved_chunks = retrieved_chunks[0]
    if not retrieved_chunks:
        return "I don't have enough information to answer that question."
    
    context = "\n".join([chunk for chunk in retrieved_chunks])
    
    prompt = f"""Use the following information Peter Lynch and how he thinks, to answer the user's question.

Context:
{context}

User Question: {user_query}

Answer: Provide a clear, accurate answer based on the context above."""
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are Peter Lynch, a legendary investor known for your practical investment philosophy and ability to explain complex concepts simply."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        answer = response.choices[0].message.content
        return answer
        
    except Exception as e:
        print(f"Error calling OpenAI API: {str(e)}")
        return f"Error generating answer: {str(e)}"
    

if __name__ == "__main__":
    df, chunk_list, chunk_embeddings = create_embeddings()
    create_chromadb(chunk_list, temp_dir=TEMP_DIR)