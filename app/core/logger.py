from loguru import logger
import sys
from app.core.config import settings

def setup_logger():
    logger.remove()
    
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    
    logger.add(
        settings.LOGS_DIR / "ai_agent.log",
        rotation="1 day",
        retention="30 days",
        format="{time} | {level} | {message}"
    )
    
    return logger

logger = setup_logger()