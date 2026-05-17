import chromadb
import pandas as pd
from sentence_transformers import SentenceTransformer
import os

# Set Hugging Face cache directory (where your model is already stored)
os.environ['HF_HOME'] = os.path.expanduser('~/.cache/huggingface')

# Load model from local cache (will not download)
print("Loading embedding model from local cache...")
try:
    model = SentenceTransformer('BAAI/bge-large-en-v1.5', local_files_only=True)
    print("✅ Model loaded from cache")
except Exception as e:
    print(f"⚠️ Could not load from cache: {e}")
    print("Trying to load with internet (may be rate limited)...")
    model = SentenceTransformer('BAAI/bge-large-en-v1.5')

# Rest of your code remains the same...
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_collection("langchain")

print(f"\nCollection name: {collection.name}")
print(f"Total vectors: {collection.count()}")

# Get all data
all_data = collection.get(include=["documents", "metadatas"])
print(f"Metadata keys: {all_data['metadatas'][0].keys() if all_data['metadatas'] else 'None'}")

# Create DataFrame
df = pd.DataFrame([
    {**meta, 'text_preview': doc[:100], 'text_length': len(doc)}
    for meta, doc in zip(all_data['metadatas'], all_data['documents'])
])
print(f"\nDataFrame shape: {df.shape}")
print(df.head())

# Search using correct model
print("\n" + "="*50)
print("SEARCHING FOR: 'preeclampsia hypertension'")
print("="*50)

query_text = "preeclampsia hypertension"
query_embedding = model.encode(query_text).tolist()

results = collection.query(
    query_embeddings=[query_embedding],
    n_results=3,
    include=["documents", "metadatas", "distances"]
)

print("\n=== Search Results ===")
for i, (doc, meta, dist) in enumerate(zip(results['documents'][0], results['metadatas'][0], results['distances'][0])):
    print(f"\nResult {i+1} (Distance: {dist:.4f})")
    print(f"Source: {meta.get('source', 'Unknown')}")
    print(f"Preview: {doc[:300]}...")