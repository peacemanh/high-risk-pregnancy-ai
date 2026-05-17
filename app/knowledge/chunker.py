# app/knowledge/chunker.py - MEMORY EFFICIENT VERSION

from typing import List, Dict, Any, Iterator
from app.core.config import settings
from app.core.logger import logger
import gc

class GuidelineChunker:
    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
    
    def _split_text_streaming(self, text: str) -> Iterator[str]:
        """Streaming text splitter - yields chunks one at a time without creating massive lists"""
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + self.chunk_size
            
            if end < text_length:
                # Try to find natural break points
                best_break = end
                for separator in ['\n\n', '\n', '. ', ' ', '']:
                    if separator:
                        break_point = text.rfind(separator, start, end)
                        if break_point != -1:
                            best_break = break_point + len(separator)
                            break
                end = best_break
            else:
                end = text_length
            
            chunk = text[start:end].strip()
            if chunk:
                yield chunk
            
            # Move start position, ensuring progress even if no separator found
            new_start = end - self.chunk_overlap
            if new_start <= start:
                new_start = start + 1  # Force progress
            start = new_start
    
    def chunk_document_streaming(self, document: Dict[str, Any]) -> Iterator[Dict[str, Any]]:
        """Stream chunks one at a time - memory efficient"""
        text = document["text"]
        metadata = document["metadata"]
        
        # Process text in chunks, yielding one at a time
        chunk_index = 0
        total_chunks_estimate = max(1, len(text) // self.chunk_size)
        
        for chunk_text in self._split_text_streaming(text):
            chunk_obj = {
                "text": chunk_text,
                "metadata": {
                    **metadata,
                    "chunk_id": chunk_index,
                    "total_chunks": total_chunks_estimate  # Will be updated later if needed
                }
            }
            yield chunk_obj
            chunk_index += 1
            
            # Free the chunk text after yielding
            del chunk_text
        
        # If we have accurate count, we could update, but not necessary for retrieval
        
        logger.debug(f"Streamed {chunk_index} chunks from {metadata['filename']}")
    
    def chunk_document(self, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Original method - creates list (memory intensive)"""
        text = document["text"]
        metadata = document["metadata"]
        
        chunks = list(self._split_text_streaming(text))
        
        chunk_objects = []
        for idx, chunk in enumerate(chunks):
            chunk_objects.append({
                "text": chunk,
                "metadata": {
                    **metadata,
                    "chunk_id": idx,
                    "total_chunks": len(chunks)
                }
            })
        
        logger.debug(f"Created {len(chunks)} chunks from {metadata['filename']}")
        return chunk_objects
    
    def chunk_all_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process all documents - memory intensive"""
        all_chunks = []
        for doc in documents:
            chunks = self.chunk_document(doc)
            all_chunks.extend(chunks)
        
        logger.info(f"Total chunks created: {len(all_chunks)}")
        return all_chunks