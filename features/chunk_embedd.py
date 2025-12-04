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

    try:
        chroma_client.delete_collection(name="peter_lynch")
        print("🗑️ Deleted existing collection")
    except:
        pass

    collection_doc_sem = chroma_client.create_collection(
        name="peter_lynch",
        metadata={"hnsw:space": "cosine"}  # Use cosine similarity
    )
    df, chunks, chunk_embeddings = create_embeddings()

    embeddings_list = chunk_embeddings.cpu().numpy().tolist() # Convert to list

    ids = [str(i) for i in range(len(chunks))]
    collection_doc_sem.upsert(
            ids=ids,
            embeddings=embeddings_list,
            documents=chunks
        )
    print(f"Created collection with {len(chunks)} chunks using COSINE distance")
        

# def query_chromadb(user_query, top_k=5):
#     chroma_client = chromadb.PersistentClient(path=TEMP_DIR)
#     collection = chroma_client.get_collection(f"peter_lynch")

#     model = get_model()
#     query_embedding = model.encode(user_query, convert_to_tensor=True)
#     query_embedding = query_embedding.cpu().numpy().tolist()

#     results = collection.query(
#         query_embeddings=query_embedding,
#         n_results=top_k,
#     )       
#     return results["documents"]


def query_chromadb(user_query, top_k=5):
    high_threshold=0.15
    very_low_threshold=0.005
    chroma_client = chromadb.PersistentClient(path=TEMP_DIR)
    collection = chroma_client.get_collection("peter_lynch")

    model = get_model()
    query_embedding = model.encode(user_query, convert_to_tensor=True)
    query_embedding = query_embedding.cpu().numpy().tolist()

    # Get more results than needed to filter properly
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
    )
    
    # Extract documents and distances
    documents = results["documents"][0] if results["documents"] else []
    distances = results["distances"][0] if results.get("distances") else []

    print(f"\nRetrieved {documents} \n with distances {distances}")
    
    similarities = [1 / (1 + dist) for dist in distances]
    
    print(f"\n🔍 Query: {user_query[:50]}...")
    print(f"📊 Similarity scores: {[f'{s:.3f}' for s in similarities]}")
    
    # Filter based on thresholds
    high_quality = [(doc, sim) for doc, sim in zip(documents, similarities) if sim >= high_threshold]
    
    if high_quality:
        filtered_chunks = [doc for doc, sim in high_quality[:top_k]]
        print(f"✅ Found {len(filtered_chunks)} high-quality chunks (similarity >= {high_threshold})")
        return [filtered_chunks]
    
    # medium_quality = [(doc, sim) for doc, sim in zip(documents, similarities) if sim >= low_threshold]
    
    # if medium_quality:
    #     filtered_chunks = [doc for doc, sim in medium_quality[:2]]
    #     print(f"⚠️ Found {len(filtered_chunks)} medium-quality chunks (similarity >= {low_threshold})")
    #     return [filtered_chunks]
    
    very_low_quality = [(doc, sim) for doc, sim in zip(documents, similarities) if sim >= very_low_threshold]
    
    if very_low_quality:
        filtered_chunks = [doc for doc, sim in very_low_quality[:2]]
        print(f"⚠️⚠️ Found {len(filtered_chunks)} low-quality chunks (similarity >= {very_low_threshold})")
        return [filtered_chunks]
    
    print(f"❌ No relevant chunks found (all similarities < {very_low_threshold})")
    if similarities:
        print(f"   Best similarity was: {similarities[0]:.3f}")
    return [[]]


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
    """Generate answer using Google FLAN-T5 model with optimized context handling"""
    if retrieved_chunks and isinstance(retrieved_chunks[0], list):
        retrieved_chunks = retrieved_chunks[0]
    if not retrieved_chunks:
        return "I don't have enough information to answer that question."
    
    retrieved_chunks = retrieved_chunks[:2]

    # Join context
    full_context = "\n".join([chunk.split('|')[1] for chunk in retrieved_chunks])

    max_context_chars = 1200  # ~300 tokens for context
    if len(full_context) > max_context_chars:
        full_context = full_context[:max_context_chars] + "..."
        print(f"Context truncated to fit model limits")

    prompt = f"""Context: {full_context}
Based on context above, provide a clear answer to question below:
Question: {user_query}"""

    # if len(prompt) > 2000:
    #     return "please provide a shorter question"
    
    try:
        # Load model (from local if available)
        tokenizer, model = load_flan_model(model_name)
        
        # Tokenize input with attention to length
        inputs = tokenizer(
            prompt, 
            return_tensors="pt", 
            max_length=512,  # FLAN-T5's hard limit
            truncation=True,
            padding=True
        )
        
        # Check if we're hitting the limit
        input_length = inputs.input_ids.shape[1]
        if input_length >= 510:
            print(f"⚠️ Warning: Input very close to 512 token limit ({input_length} tokens)")
        
        # Generate response with better parameters
        with torch.no_grad():
            outputs = model.generate(
                inputs.input_ids,
                max_new_tokens=200,  # Generate up to 200 NEW tokens (not total)
                num_beams=4,         # Beam search for better quality
                early_stopping=True,
                temperature=0.7,     # Some randomness
                do_sample=True,
                top_p=0.9,
                repetition_penalty=1.2,  # Reduce repetition
                no_repeat_ngram_size=3   # Avoid repeating 3-grams
            )
        
        answer = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Post-process: Remove any repeated context
        if answer.startswith("Context:") or answer.startswith("Question:"):
            # Model sometimes echoes the prompt
            answer = answer.split("Answer:")[-1].strip()
        
        return answer if answer else "I couldn't generate a proper answer. Please try rephrasing your question."
        
    except Exception as e:
        print(f"Error using FLAN model: {str(e)}")
        return f"Error generating answer with FLAN: {str(e)}"

def generate_answer(user_query, retrieved_chunks, model_type="openai", model_name="gpt-4o-mini"):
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