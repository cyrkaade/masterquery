"""Logging system for audit trail and interaction tracking."""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
import json

# Create logs directory if it doesn't exist
Path("logs").mkdir(exist_ok=True)

class InteractionLogger:
    """Logs all chatbot interactions for audit and improvement."""
    
    def __init__(self, log_file: str = "logs/interactions.log"):
        self.log_file = log_file
        self.setup_logger()
    
    def setup_logger(self):
        """Configure the logger."""
        self.logger = logging.getLogger("interaction_logger")
        self.logger.setLevel(logging.INFO)
        
        # File handler
        file_handler = logging.FileHandler(self.log_file)
        file_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        
        # Add handler if not already added
        if not self.logger.handlers:
            self.logger.addHandler(file_handler)
    
    def log_interaction(
        self,
        user_query: str,
        sql_query: str = None,
        response: Any = None,
        error: str = None,
        execution_time: float = None
    ):
        """Log a complete interaction."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "user_query": user_query,
            "sql_query": sql_query,
            "error": error,
            "execution_time_ms": execution_time * 1000 if execution_time else None,
            "success": error is None
        }
        
        if response is not None:
            if isinstance(response, dict):
                log_entry["response_type"] = response.get("type", "unknown")
                log_entry["row_count"] = response.get("row_count", 0)
            else:
                log_entry["response"] = str(response)
        
        self.logger.info(json.dumps(log_entry, default=str))
    
    def log_error(self, error_type: str, error_message: str, context: Dict = None):
        """Log an error with context."""
        error_entry = {
            "timestamp": datetime.now().isoformat(),
            "error_type": error_type,
            "error_message": error_message,
            "context": context or {}
        }
        self.logger.error(json.dumps(error_entry, default=str))

# Global logger instance
interaction_logger = InteractionLogger()

