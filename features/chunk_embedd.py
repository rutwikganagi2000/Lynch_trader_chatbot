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


# def generate_answer_flan(user_query, retrieved_chunks, model_name="google/flan-t5-base"):
#     """Generate detailed answer using Google FLAN-T5 model"""
#     if retrieved_chunks and isinstance(retrieved_chunks[0], list):
#         retrieved_chunks = retrieved_chunks[0]
#     if not retrieved_chunks:
#         return "I don't have enough information to answer that question."
    
#     # Truncate context to fit model limits
#     full_context = "\n".join([chunk for chunk in retrieved_chunks])
#     max_context_chars = 1200  # ~300 tokens for context
#     if len(full_context) > max_context_chars:
#         full_context = full_context[:max_context_chars] + "..."
    
#     # IMPROVED PROMPT: Explicitly ask for detailed explanation
#     prompt = f"""Context: {full_context}

# Question: {user_query}

# Provide a detailed explanation for the question based on the context above.

# Detailed Answer:"""
    
#     try:
#         tokenizer, model = load_flan_model(model_name)
        
#         inputs = tokenizer(
#             prompt, 
#             return_tensors="pt", 
#             max_length=512,
#             truncation=True,
#             padding=True
#         )
        
#         input_length = inputs.input_ids.shape[1]
#         print(f"📝 Input tokens: {input_length}/512")
        
#         # IMPROVED GENERATION PARAMETERS for longer, more detailed output
#         with torch.no_grad():
#             outputs = model.generate(
#                 inputs.input_ids,
#                 max_new_tokens=300,          # Increased from 200
#                 min_length=50,               # Force minimum length
#                 num_beams=5,                 # More beams = better quality
#                 early_stopping=False,        # Don't stop too early!
#                 temperature=0.8,             # Slightly higher for creativity
#                 do_sample=True,
#                 top_p=0.92,                  # Slightly higher
#                 top_k=50,                    # Add top-k sampling
#                 repetition_penalty=1.3,      # Stronger penalty
#                 length_penalty=1.5,          # IMPORTANT: Encourage longer outputs
#                 no_repeat_ngram_size=3,
#             )
        
#         answer = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
#         # Post-process
#         answer = answer.strip()
        
#         # If answer is too short, flag it
#         if len(answer.split()) < 20:
#             print(f"⚠️ Warning: Short answer generated ({len(answer.split())} words)")
        
#         return answer if answer else "I couldn't generate a proper answer."
        
#     except Exception as e:
#         print(f"Error using FLAN model: {str(e)}")
#         return f"Error generating answer with FLAN: {str(e)}"


def generate_answer_flan(user_query, retrieved_chunks, model_name="google/flan-t5-base"):
    """Generate answer using improved prompt engineering"""
    if retrieved_chunks and isinstance(retrieved_chunks[0], list):
        retrieved_chunks = retrieved_chunks[0]
    if not retrieved_chunks:
        return "I don't have enough information to answer that question."
    
    full_context = "\n".join([chunk for chunk in retrieved_chunks])
    if len(full_context) > 1200:
        full_context = full_context[:1200] + "..."
    
    # BETTER PROMPT TEMPLATES based on question type
    
    # Detect question type
#     user_query_lower = user_query.lower()
    
#     if any(word in user_query_lower for word in ['what is', 'define', 'explain']):
#         # Definitional question
#         prompt = f"""Context: {full_context}

# Question: {user_query}

# Write a detailed explanation that covers:
# - Definition and meaning
# - Why it's important
# - How it applies in practice

# Answer (3-4 sentences):"""
    
#     elif any(word in user_query_lower for word in ['how', 'how to', 'how do']):
#         # How-to question
#         prompt = f"""Context: {full_context}

# Question: {user_query}

# Provide step-by-step guidance including:
# - The main approach
# - Key considerations
# - Practical tips

# Detailed Answer:"""
    
#     elif any(word in user_query_lower for word in ['why', 'reason']):
#         # Why question
#         prompt = f"""Context: {full_context}

# Question: {user_query}

# Explain the reasoning thoroughly:
# - The main reason
# - Supporting factors
# - Investment implications

# Complete Explanation:"""
    
#     else:
#         # General question
    prompt = f"""Context: {full_context}

Question: {user_query}

As Peter Lynch, provide a thorough answer covering the key principles and practical implications. Write at least 3-4 sentences.

Comprehensive Answer:"""
    
    try:
        tokenizer, model = load_flan_model(model_name)
        
        inputs = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
        
        with torch.no_grad():
            outputs = model.generate(
                inputs.input_ids,
                max_new_tokens=250,
                min_length=60,              # Force minimum length
                num_beams=5,
                temperature=0.85,
                do_sample=True,
                top_p=0.92,
                top_k=50,
                repetition_penalty=1.3,
                length_penalty=1.5,         # Encourage longer outputs
                no_repeat_ngram_size=3,
                early_stopping=False        # Don't stop early!
            )
        
        answer = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
        
        # Quality check
        word_count = len(answer.split())
        print(f"📊 Generated {word_count} words")
        
        if word_count < 15:
            # Answer is too short, try to expand
            print("⚠️ Answer too short, attempting expansion...")
            expansion_prompt = f"{answer}. Explain this further with more details:"
            
            exp_inputs = tokenizer(expansion_prompt, return_tensors="pt", max_length=256, truncation=True)
            with torch.no_grad():
                exp_outputs = model.generate(
                    exp_inputs.input_ids,
                    max_new_tokens=150,
                    min_length=40,
                    temperature=0.85,
                    length_penalty=1.6
                )
            expansion = tokenizer.decode(exp_outputs[0], skip_special_tokens=True).strip()
            
            if expansion and expansion != answer:
                answer = f"{answer} {expansion}"
        
        return answer if answer else "I couldn't generate a proper answer."
        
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