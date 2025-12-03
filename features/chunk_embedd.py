from sentence_transformers import SentenceTransformer
from sentence_transformers import util
import pandas as pd
import numpy as np
import chromadb

from openai import OpenAI
import os
from dotenv import load_dotenv
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import torch

load_dotenv()

client = OpenAI()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

TEMP_DIR = 'chromadb_peter_lynch'
MODEL_DIR = './models'  # Local model directory

# Cache for FLAN models
_flan_models = {}
_embedding_model = None

def get_model():
    """Load sentence transformer from local directory"""
    global _embedding_model
    
    if _embedding_model is None:
        local_path = os.path.join(MODEL_DIR, "paraphrase-MiniLM-L6-v2")
        
        if os.path.exists(local_path):
            print(f"📂 Loading embedding model from local directory: {local_path}")
            _embedding_model = SentenceTransformer(local_path)
        else:
            print(f"⚠️ Local model not found. Downloading from HuggingFace...")
            _embedding_model = SentenceTransformer('sentence-transformers/paraphrase-MiniLM-L6-v2')
            # Save for next time
            os.makedirs(MODEL_DIR, exist_ok=True)
            _embedding_model.save(local_path)
    
    return _embedding_model

def tracking_fun():
    i = 0
    while i < 1000:
        i += 1
        yield i

def create_embeddings():
    print(f"Loading Q&A dataset...")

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

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
    )       
    return results["documents"]


def load_flan_model(model_name):
    """Load FLAN-T5 model from local directory or download if not found"""
    if model_name not in _flan_models:
        # Convert model name to local path
        local_model_name = model_name.replace("/", "_")
        local_path = os.path.join(MODEL_DIR, local_model_name)
        
        if os.path.exists(local_path):
            print(f"📂 Loading {model_name} from local directory...")
            tokenizer = AutoTokenizer.from_pretrained(local_path)
            model = AutoModelForSeq2SeqLM.from_pretrained(local_path)
            print(f"✅ {model_name} loaded from local storage!")
        else:
            print(f"⚠️ Local model not found. Downloading {model_name}...")
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            # Save for next time
            os.makedirs(local_path, exist_ok=True)
            tokenizer.save_pretrained(local_path)
            model.save_pretrained(local_path)
            print(f"✅ {model_name} downloaded and saved!")
        
        _flan_models[model_name] = (tokenizer, model)
    
    return _flan_models[model_name]


def generate_answer_flan(user_query, retrieved_chunks, model_name="google/flan-t5-base"):
    """Generate answer using Google FLAN-T5 model"""
    if retrieved_chunks and isinstance(retrieved_chunks[0], list):
        retrieved_chunks = retrieved_chunks[0]
    if not retrieved_chunks:
        return "I don't have enough information to answer that question."
    
    context = "\n".join([chunk for chunk in retrieved_chunks])
    
    prompt = f"""You are Peter Lynch, a legendary investor. Use the following information to answer the question.

Context:
{context}

Question: {user_query}

Answer:"""
    
    try:
        # Load model (from local if available)
        tokenizer, model = load_flan_model(model_name)
        
        # Tokenize input
        inputs = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
        
        # Generate response
        with torch.no_grad():
            outputs = model.generate(
                inputs.input_ids,
                max_length=300,
                num_beams=4,
                early_stopping=True,
                temperature=0.7,
                do_sample=True,
                top_p=0.9
            )
        
        answer = tokenizer.decode(outputs[0], skip_special_tokens=True)
        return answer
        
    except Exception as e:
        print(f"Error using FLAN model: {str(e)}")
        return f"Error generating answer with FLAN: {str(e)}"


def generate_answer(user_query, retrieved_chunks, model_type="openai", model_name="gpt-4o-mini"):
    """
    Generate answer using specified model
    
    Args:
        user_query: User's question
        retrieved_chunks: Context from ChromaDB
        model_type: "openai" or "flan"
        model_name: Specific model name (e.g., "gpt-4o-mini" or "google/flan-t5-base")
    """
    if model_type == "flan":
        return generate_answer_flan(user_query, retrieved_chunks, model_name)
    
    # OpenAI model (existing code)
    if retrieved_chunks and isinstance(retrieved_chunks[0], list):
        retrieved_chunks = retrieved_chunks[0]
    if not retrieved_chunks:
        return "I don't have enough information to answer that question."
    
    context = "\n".join([chunk for chunk in retrieved_chunks])
    
    prompt = f"""Use the following information about Peter Lynch and how he thinks, to answer the user's question.

Context:
{context}

User Question: {user_query}

Answer: Provide a clear, accurate answer based on the context above."""
    
    try:
        response = client.chat.completions.create(
            model=model_name,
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

#
def check_models_status():
    """Check which models are available locally"""
    status = {
        "embedding_model": os.path.exists(os.path.join(MODEL_DIR, "paraphrase-MiniLM-L6-v2")),
        "flan_small": os.path.exists(os.path.join(MODEL_DIR, "google_flan-t5-small")),
        "flan_base": os.path.exists(os.path.join(MODEL_DIR, "google_flan-t5-base")),
        "flan_large": os.path.exists(os.path.join(MODEL_DIR, "google_flan-t5-large"))
    }
    return status
    

if __name__ == "__main__":
    df, chunk_list, chunk_embeddings = create_embeddings()
    create_chromadb(chunk_list, temp_dir=TEMP_DIR)