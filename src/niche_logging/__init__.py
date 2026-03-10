"""
Niche Logging - A dynamic logging system for Python applications.

This package provides:
- Dynamic logger naming based on calling context
- Configurable logging with YAML
- Function call logging decorator
- Conversation context management
"""

from .logging_config import setup_logging, log_function_call, get_adaptive_logger
from .adaptive_logger import AdaptiveLogger, LoggerConfig, LogLevel, LogCategory
from .conversation_context import ContextManager

__version__ = '0.1.0'
__author__ = 'Author'
__email__ = 'author@example.com'
__all__ = [
    'setup_logging',
    'log_function_call',
    'get_adaptive_logger',
    'AdaptiveLogger',
    'LoggerConfig',
    'LogLevel',
    'LogCategory',
    'ContextManager'
]
