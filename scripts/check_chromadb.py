# scripts/check_chromadb.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import settings
from app.knowledge.indexer import GuidelineIndexer, HuggingFaceEmbeddingsWrapper
from app.core.logger import logger
import chromadb

def check_chromadb_direct():
    """Directly check ChromaDB without using your indexer"""
    
    print("\n" + "=" * 60)
    print("CHROMADB DIRECT INSPECTION")
    print("=" * 60)
    
    # Check if directory exists
    print(f"\n1. ChromaDB Directory:")
    print(f"   Path: {settings.CHROMA_DB_DIR}")
    print(f"   Exists: {settings.CHROMA_DB_DIR.exists()}")
    
    if settings.CHROMA_DB_DIR.exists():
        # List files in directory
        files = list(settings.CHROMA_DB_DIR.glob("*"))
        print(f"   Files: {len(files)}")
        for f in files[:10]:  # Show first 10 files
            size = f.stat().st_size if f.is_file() else "DIR"
            print(f"     - {f.name} ({size})")
    
    try:
        # Try to connect with persistent client
        print(f"\n2. Connecting to ChromaDB...")
        client = chromadb.PersistentClient(path=str(settings.CHROMA_DB_DIR))
        
        # List all collections
        collections = client.list_collections()
        print(f"   Collections found: {len(collections)}")
        
        for collection in collections:
            print(f"     - {collection.name}")
            # Get collection count
            count = collection.count()
            print(f"       Count: {count} vectors")
            
            # Peek at first few items
            if count > 0:
                peek = collection.peek(limit=2)
                print(f"       Sample metadata: {peek['metadatas'][0] if peek['metadatas'] else 'None'}")
        
        if len(collections) == 0:
            print("   ⚠️ No collections found in ChromaDB!")
            return False
            
        return len(collections) > 0
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def check_with_indexer():
    """Check using your GuidelineIndexer"""
    
    print("\n" + "=" * 60)
    print("CHECKING WITH GUIDELINEINDEXER")
    print("=" * 60)
    
    try:
        print(f"\n1. Initializing indexer...")
        indexer = GuidelineIndexer()
        
        print(f"\n2. Loading existing index...")
        has_index = indexer.load_existing_index()
        print(f"   Index loaded: {has_index}")
        
        if has_index and indexer.vector_store:
            print(f"\n3. Vector store info:")
            print(f"   Type: {type(indexer.vector_store)}")
            
            # Try to get count
            try:
                # For ChromaDB
                if hasattr(indexer.vector_store, '_collection'):
                    count = indexer.vector_store._collection.count()
                    print(f"   Collection count: {count}")
                    
                    # Test query
                    print(f"\n4. Testing query...")
                    test_query = "danger signs pregnancy"
                    results = indexer.vector_store.similarity_search_with_score(test_query, k=2)
                    print(f"   Results: {len(results)}")
                    
                    for i, (doc, score) in enumerate(results, 1):
                        print(f"\n   Result {i}:")
                        print(f"     Score: {score:.4f}")
                        print(f"     Source: {doc.metadata.get('source', 'Unknown')}")
                        print(f"     Preview: {doc.page_content[:150]}...")
                    
                    return count > 0
                else:
                    print("   No _collection attribute found")
            except Exception as e:
                print(f"   Error getting count: {e}")
        else:
            print("   No vector store available")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    return False

def check_retriever_directly():
    """Test the RetrieverService directly"""
    
    print("\n" + "=" * 60)
    print("TESTING RETRIEVER SERVICE")
    print("=" * 60)
    
    try:
        from app.rag.retriever import RetrieverService
        from app.knowledge.indexer import GuidelineIndexer
        
        indexer = GuidelineIndexer()
        indexer.load_existing_index()
        
        retriever = RetrieverService(indexer)
        
        print(f"\n1. Testing retrieval...")
        test_query = "blood pressure normal pregnancy"
        results = retriever.retrieve(test_query, k=3)
        
        print(f"   Retrieved chunks: {len(results)}")
        
        if results:
            for i, chunk in enumerate(results, 1):
                print(f"\n   Chunk {i}:")
                print(f"     Source: {chunk.get('source')}")
                print(f"     Filename: {chunk.get('filename')}")
                print(f"     Score: {chunk.get('relevance_score')}")
                print(f"     Text preview: {chunk.get('text', '')[:100]}...")
        else:
            print("   ⚠️ No results retrieved!")
            
        return len(results) > 0
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n🔍 CHROMADB DIAGNOSTICS TOOL")
    
    # Check 1: Direct inspection
    has_data = check_chromadb_direct()
    
    # Check 2: Via indexer
    has_index = check_with_indexer()
    
    # Check 3: Via retriever
    can_retrieve = check_retriever_directly()
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Direct ChromaDB inspection: {'✅ Has data' if has_data else '❌ No data'}")
    print(f"GuidelineIndexer can load: {'✅ Yes' if has_index else '❌ No'}")
    print(f"Retriever can fetch: {'✅ Yes' if can_retrieve else '❌ No'}")
    
    if not has_data:
        print("\n⚠️ ChromaDB is empty! Please run your ingestion script:")
        print("   python scripts/ingest_guidelines.py")
    elif has_data and not can_retrieve:
        print("\n⚠️ ChromaDB has data but retriever can't access it!")
        print("   Check if the collection name matches in indexer and retriever")