import logging
import os
from datetime import datetime

def setup_file_logging():
    """Set up detailed file logging for LLM requests and responses"""
    
    # Create logs directory if it doesn't exist
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Create a unique log file for this session
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = f"{log_dir}/llm_detailed_{timestamp}.log"
    
    # Configure logger
    logger = logging.getLogger('llm_detailed')
    logger.setLevel(logging.DEBUG)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # File handler with detailed formatting
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    
    # Console handler for important messages
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Detailed formatter
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    
    # Simple formatter for console
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    )
    
    file_handler.setFormatter(detailed_formatter)
    console_handler.setFormatter(simple_formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger, log_file

# Initialize logger
logger, current_log_file = setup_file_logging()

def log_llm_request(node_id, provider, model, system_prompt, user_prompt, temperature):
    """Log LLM request details"""
    logger.info(f"LLM REQUEST [{node_id}] - Provider: {provider}, Model: {model}")
    logger.debug(f"System Prompt: {system_prompt}")
    logger.debug(f"User Prompt: {user_prompt}")
    logger.debug(f"Temperature: {temperature}")

def log_llm_response(node_id, response, duration_ms):
    """Log LLM response details"""
    if isinstance(response, dict):
        if response.get('error'):
            logger.error(f"LLM ERROR [{node_id}] ({duration_ms}ms): {response['error']}")
        elif response.get('content'):
            content = response['content']
            logger.info(f"LLM SUCCESS [{node_id}] ({duration_ms}ms): {len(content)} chars")
            logger.debug(f"Full Response: {content}")
        else:
            logger.warning(f"LLM UNKNOWN [{node_id}] ({duration_ms}ms): {response}")
    else:
        logger.warning(f"LLM INVALID [{node_id}] ({duration_ms}ms): {type(response)} - {response}")

def log_llm_exception(node_id, exception, duration_ms):
    """Log LLM exception details"""
    logger.error(f"LLM EXCEPTION [{node_id}] ({duration_ms}ms): {str(exception)}")
    logger.debug(f"Exception type: {type(exception).__name__}")

def get_current_log_file():
    """Get the current log file path"""
    return current_log_file
