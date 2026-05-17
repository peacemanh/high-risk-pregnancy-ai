#!/usr/bin/env python3
"""
Memory-efficient ingestion using streaming chunker
Processes one PDF at a time WITHOUT loading all chunks into memory
"""

import sys
import gc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.knowledge.loader import GuidelineLoader
from app.knowledge.chunker import GuidelineChunker
from app.knowledge.indexer import GuidelineIndexer
from app.core.logger import logger
from app.core.config import settings
import chromadb

async def main():
    logger.info("=" * 70)
    logger.info("MEMORY-EFFICIENT INGESTION (STREAMING CHUNKS)")
    logger.info("=" * 70)
    
    # Clear existing ChromaDB
    if settings.CHROMA_DB_DIR.exists():
        import shutil
        shutil.rmtree(settings.CHROMA_DB_DIR)
    
    settings.CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)
    
    pdf_files = list(settings.GUIDELINES_DIR.glob("*.pdf"))
    logger.info(f"Found {len(pdf_files)} PDF files")
    
    chunker = GuidelineChunker()
    indexer = None
    total_chunks = 0
    
    for idx, pdf_path in enumerate(pdf_files, 1):
        logger.info(f"\n{'=' * 60}")
        logger.info(f"📄 Processing {idx}/{len(pdf_files)}: {pdf_path.name}")
        logger.info(f"{'=' * 60}")
        
        try:
            # STEP 1: Load PDF (this still uses memory, but only one PDF at a time)
            logger.info("   📖 Loading PDF...")
            document = GuidelineLoader.load_pdf(pdf_path)
            logger.info(f"      {document['metadata']['num_pages']} pages, {len(document['text'])} chars")
            
            # STEP 2: Process chunks ONE AT A TIME using streaming
            logger.info("   ✂️  Streaming chunks...")
            
            # Initialize batch storage for this PDF
            batch_chunks = []
            BATCH_SIZE = 20  # Process 20 chunks at a time to avoid memory blow
            
            for chunk in chunker.chunk_document_streaming(document):
                batch_chunks.append(chunk)
                
                # When batch is full, index it and free memory
                if len(batch_chunks) >= BATCH_SIZE:
                    logger.info(f"      Indexing batch of {len(batch_chunks)} chunks...")
                    
                    if indexer is None:
                        indexer = GuidelineIndexer()
                        indexer.index_chunks(batch_chunks)
                    else:
                        indexer.add_chunks(batch_chunks)
                    
                    total_chunks += len(batch_chunks)
                    
                    # Clear batch and force garbage collection
                    batch_chunks.clear()
                    gc.collect()
                    
                    logger.info(f"      Total chunks so far: {total_chunks}")
            
            # Process any remaining chunks
            if batch_chunks:
                logger.info(f"      Indexing final batch of {len(batch_chunks)} chunks...")
                if indexer is None:
                    indexer = GuidelineIndexer()
                    indexer.index_chunks(batch_chunks)
                else:
                    indexer.add_chunks(batch_chunks)
                
                total_chunks += len(batch_chunks)
                batch_chunks.clear()
            
            # STEP 3: Free PDF document
            logger.info("   🗑️  Freeing PDF memory...")
            del document
            gc.collect()
            
            logger.info(f"   ✅ Completed! Total chunks: {total_chunks}")
            
        except Exception as e:
            logger.error(f"   ❌ Failed: {e}")
            import traceback
            traceback.print_exc()
    
    # Final verification
    logger.info(f"\n{'=' * 70}")
    logger.info("VERIFYING INDEX")
    
    if indexer and indexer.vector_store:
        try:
            client = chromadb.PersistentClient(path=str(settings.CHROMA_DB_DIR))
            collections = client.list_collections()
            
            for collection in collections:
                count = collection.count()
                logger.info(f"✅ Collection '{collection.name}': {count} vectors")
                
                if count > 0:
                    test_query = "diabetes pregnancy blood pressure"
                    results = collection.query(query_texts=[test_query], n_results=2)
                    if results['documents'] and results['documents'][0]:
                        logger.info(f"   ✅ Test query successful!")
        except Exception as e:
            logger.error(f"Verification failed: {e}")
    
    logger.info(f"\n✅ Ingestion complete! Total chunks: {total_chunks}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())