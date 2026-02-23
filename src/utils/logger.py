"""
Logging configuration using loguru
Provides centralized logging for the application with file rotation
"""
import sys
from pathlib import Path
from loguru import logger


# Define logs directory in project root
BASE_DIR = Path(__file__).resolve().parent.parent.parent
LOGS_DIR = BASE_DIR / "logs"

# Create logs directory if it doesn't exist
LOGS_DIR.mkdir(exist_ok=True)


def setup_logger():
    """
    Configure loguru logger with file rotation and console output
    
    Features:
    - Console output with color formatting
    - File logging with 25MB rotation
    - Separate files for different log levels
    - JSON format for error logs
    """
    
    # Remove default handler
    logger.remove()
    
    # Console handler - colored output for development
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
        colorize=True,
    )
    
    # Main log file - all logs with rotation
    logger.add(
        LOGS_DIR / "app.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        rotation="25 MB",  # Rotate when file reaches 25MB
        retention="30 days",  # Keep logs for 30 days
        compression="zip",  # Compress rotated logs
        encoding="utf-8",
    )
    
    # Error log file - only errors and critical
    logger.add(
        LOGS_DIR / "errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="25 MB",
        retention="60 days",  # Keep error logs longer
        compression="zip",
        encoding="utf-8",
        backtrace=True,  # Include full traceback
        diagnose=True,  # Include variable values in traceback
    )
    
    # Traceback log file - full exception tracebacks
    logger.add(
        LOGS_DIR / "traceback.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line}\n{message}",
        level="ERROR",
        rotation="25 MB",
        retention="60 days",  # Keep traceback logs longer
        compression="zip",
        encoding="utf-8",
        backtrace=True,  # Include full traceback
        diagnose=True,  # Include variable values in traceback
        filter=lambda record: record["exception"] is not None,  # Only log entries with exceptions
    )
    
    # Access log file - for HTTP requests
    logger.add(
        LOGS_DIR / "access.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {message}",
        level="INFO",
        rotation="25 MB",
        retention="14 days",
        compression="zip",
        encoding="utf-8",
        filter=lambda record: "access" in record["extra"],
    )
    
    logger.info("Logger initialized successfully")
    logger.info(f"Logs directory: {LOGS_DIR}")
    
    return logger


# Initialize logger on module import
app_logger = setup_logger()


# Utility function to get logger with context
def get_logger(name: str):
    """
    Get logger instance with specific context name
    
    Args:
        name: Context name (usually __name__ of the module)
        
    Returns:
        Logger instance with context
    """
    return logger.bind(name=name)


# Export
__all__ = ["app_logger", "get_logger", "logger"]
