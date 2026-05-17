# reset_db.py
import shutil
from pathlib import Path
from app.core.config import settings
from app.core.logger import logger

def reset_knowledge_base():
    """
    Completely deletes the ChromaDB storage directory to start fresh.
    Run this script explicitly when you need to wipe the vector store.
    """
    db_path = Path(settings.CHROMA_DB_DIR)
    
    print(f"--- Database Reset Tool ---")
    
    if db_path.exists() and db_path.is_dir():
        try:
            # Check if directory is empty first
            if not any(db_path.iterdir()):
                print(f"Directory {db_path} is already empty.")
                return

            logger.info(f"Wiping database at {db_path}...")
            # We use shutil.rmtree to remove the directory and all its contents
            shutil.rmtree(db_path)
            
            # Recreate the directory so the indexer doesn't crash on a missing path
            db_path.mkdir(parents=True, exist_ok=True)
            
            logger.info("Database wiped successfully.")
            print(f"Success: {db_path} has been cleared.")
            
        except PermissionError:
            logger.error("Permission Denied: Ensure no other process (like the FastAPI app) is running.")
            print("Error: Could not delete files. Close any apps using the database first.")
        except Exception as e:
            logger.error(f"Failed to wipe database: {e}")
            print(f"Error: {e}")
    else:
        print(f"Path not found: {db_path}. Nothing to reset.")

if __name__ == "__main__":
    # This block runs only when you execute: python reset_db.py
    confirm = input("This will delete ALL indexed data. Are you sure? (y/n): ")
    if confirm.lower() == 'y':
        reset_knowledge_base()
    else:
        print("Reset cancelled.")