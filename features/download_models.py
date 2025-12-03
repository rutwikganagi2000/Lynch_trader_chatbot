from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from sentence_transformers import SentenceTransformer
import os

# Directory to store models
MODEL_DIR = "./models"
os.makedirs(MODEL_DIR, exist_ok=True)

def download_flan_models():
    """Download all FLAN-T5 models"""
    flan_models = [
        "google/flan-t5-small",
        "google/flan-t5-base",
        "google/flan-t5-large"
    ]
    #
    print("📥 Downloading FLAN-T5 models...")
    for model_name in flan_models:
        print(f"\n⏬ Downloading {model_name}...")
        model_path = os.path.join(MODEL_DIR, model_name.replace("/", "_"))
        
        try:
            # Download tokenizer
            print(f"  - Downloading tokenizer...")
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            tokenizer.save_pretrained(model_path)
            
            # Download model
            print(f"  - Downloading model...")
            model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            model.save_pretrained(model_path)
            
            print(f"  ✅ {model_name} downloaded successfully to {model_path}")
        except Exception as e:
            print(f"  ❌ Error downloading {model_name}: {str(e)}")

def download_embedding_model():
    """Download sentence transformer for embeddings"""
    print("\n📥 Downloading embedding model...")
    embedding_model_name = 'sentence-transformers/paraphrase-MiniLM-L6-v2'
    model_path = os.path.join(MODEL_DIR, "paraphrase-MiniLM-L6-v2")
    
    try:
        model = SentenceTransformer(embedding_model_name)
        model.save(model_path)
        print(f"✅ Embedding model downloaded successfully to {model_path}")
    except Exception as e:
        print(f"❌ Error downloading embedding model: {str(e)}")

if __name__ == "__main__":
    print(f"saved to: {os.path.abspath(MODEL_DIR)}")
    print("="*60)
    
    download_embedding_model()
    download_flan_models()
    
    print("\n" + "="*60)
    print("✅ All models downloaded successfully!")
    print(f"📂 Total size: ~{sum(os.path.getsize(os.path.join(dirpath, filename)) for dirpath, dirnames, filenames in os.walk(MODEL_DIR) for filename in filenames) / (1024**3):.2f} GB")
    print("\n💡 You can now run the application offline!")