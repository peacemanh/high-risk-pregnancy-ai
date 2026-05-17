from pathlib import Path
from typing import List, Dict, Any, Iterator
import pdfplumber
from app.core.logger import logger
from app.core.exceptions import KnowledgeBaseException
from app.core.config import settings

class GuidelineLoader:
    @staticmethod
    def load_pdf(pdf_path: Path) -> Dict[str, Any]:
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                
                return {
                    "text": text,
                    "metadata": {
                        "filename": pdf_path.name,
                        "source": pdf_path.stem,
                        "num_pages": len(pdf.pages)
                    }
                }
        except Exception as e:
            logger.error(f"Failed to load PDF {pdf_path}: {e}")
            raise KnowledgeBaseException(f"PDF loading failed: {e}")
    
    @staticmethod
    def load_all_guidelines() -> List[Dict[str, Any]]:
        """Load all guidelines at once (memory intensive)"""
        if not settings.GUIDELINES_DIR.exists():
            raise KnowledgeBaseException(f"Guidelines directory not found")
        
        pdf_files = list(settings.GUIDELINES_DIR.glob("*.pdf"))
        if not pdf_files:
            raise KnowledgeBaseException(f"No PDF files found")
        
        documents = []
        for pdf_path in pdf_files:
            logger.info(f"Loading {pdf_path.name}")
            doc = GuidelineLoader.load_pdf(pdf_path)
            documents.append(doc)
        
        logger.info(f"Loaded {len(documents)} guideline documents")
        return documents
    
    @staticmethod
    def load_guidelines_incrementally() -> Iterator[Dict[str, Any]]:
        """Generator that yields one PDF at a time (memory efficient)"""
        if not settings.GUIDELINES_DIR.exists():
            raise KnowledgeBaseException(f"Guidelines directory not found")
        
        pdf_files = list(settings.GUIDELINES_DIR.glob("*.pdf"))
        if not pdf_files:
            raise KnowledgeBaseException(f"No PDF files found")
        
        logger.info(f"Found {len(pdf_files)} PDF files for incremental loading")
        
        for pdf_path in pdf_files:
            logger.info(f"Loading {pdf_path.name}")
            yield GuidelineLoader.load_pdf(pdf_path)