import logging.config
import yaml
import os
import functools
import inspect

from .adaptive_logger import AdaptiveLogger, LoggerConfig, LogLevel, LogCategory

# Global instance of AdaptiveLogger
adaptive_logger_instance = None

def setup_logging(default_path='logging_config.yaml', default_level=LogLevel.INFO, env_key='LOG_CFG', config: LoggerConfig = None):
    """
    Setup logging configuration. Initializes the AdaptiveLogger.
    """
    global adaptive_logger_instance
    
    if config is None:
        config = LoggerConfig(min_level=default_level)

    path = default_path
    value = os.getenv(env_key, None)
    if value:
        path = value
    
    if os.path.exists(path):
        with open(path, 'rt') as f:
            try:
                yaml_config = yaml.safe_load(f.read())
                # Apply YAML config to LoggerConfig
                if 'min_level' in yaml_config:
                    config.min_level = LogLevel[yaml_config['min_level'].upper()]
                if 'low_frequency_threshold' in yaml_config:
                    config.low_frequency_threshold = yaml_config['low_frequency_threshold']
                if 'high_frequency_threshold' in yaml_config:
                    config.high_frequency_threshold = yaml_config['high_frequency_threshold']
                if 'max_bytes_per_second' in yaml_config:
                    config.max_bytes_per_second = yaml_config['max_bytes_per_second']
                if 'max_bytes_per_file' in yaml_config:
                    config.max_bytes_per_file = yaml_config['max_bytes_per_file']
                if 'base_sampling_rate' in yaml_config:
                    config.base_sampling_rate = yaml_config['base_sampling_rate']
                if 'log_file_path' in yaml_config:
                    config.log_file_path = yaml_config['log_file_path']

                # For standard logging, if still used for other handlers
                if 'logging' in yaml_config:
                    logging.config.dictConfig(yaml_config['logging'])

            except Exception as e:
                print(f"Error in Adaptive Logging Configuration. Using default configs: {e}")
    else:
        print("Failed to load configuration file for AdaptiveLogger, Using default configs")

    adaptive_logger_instance = AdaptiveLogger(config)

def get_adaptive_logger() -> AdaptiveLogger:
    """
    Returns the singleton instance of the AdaptiveLogger.
    Ensures setup_logging has been called.
    """
    if adaptive_logger_instance is None:
        setup_logging() # Initialize with defaults if not already set up
    return adaptive_logger_instance

def log_function_call(level: LogLevel = LogLevel.DEBUG, category: LogCategory = LogCategory.DEFAULT):
    """
    A decorator to log function entry and exit, and optionally arguments and return values
    using the AdaptiveLogger.
    """
    def decorator(func):
        logger = get_adaptive_logger()

        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                logger.log(level, category, f"Entering async function {func.__name__} with args: {args}, kwargs: {kwargs}")
                try:
                    result = await func(*args, **kwargs)
                    logger.log(level, category, f"Exiting async function {func.__name__}. Returned: {result}")
                    return result
                except Exception as e:
                    logger.error(category, f"Exception in async function {func.__name__}: {e}", exc_info=True)
                    raise
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                logger.log(level, category, f"Entering sync function {func.__name__} with args: {args}, kwargs: {kwargs}")
                try:
                    result = func(*args, **kwargs)
                    logger.log(level, category, f"Exiting sync function {func.__name__}. Returned: {result}")
                    return result
                except Exception as e:
                    logger.error(category, f"Exception in sync function {func.__name__}: {e}", exc_info=True)
                    raise
            return sync_wrapper
    return decorator
