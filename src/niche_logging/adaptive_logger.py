import logging
import time
import os
import threading
from enum import Enum
from collections import defaultdict
import inspect
import random

# 1. LogCategory: Enum for different subsystems
class LogCategory(Enum):
    COMPUTATION = "Computation"
    ENGINE = "Engine"
    PROMISE = "Promise"
    PROPERTY = "Property"
    EXECUTION = "Execution"
    SNAPSHOT = "Snapshot"
    REGISTRY = "Registry"
    CONCURRENCY = "Concurrency"
    IO = "IO"
    LIFECYCLE = "Lifecycle"
    MONITORING = "Monitoring"
    ERROR_HANDLING = "ErrorHandling"
    DEFAULT = "Default" # A default category for logs without explicit category

# 2. LogLevel: Standard logging levels (using Python's built-in logging levels)
# We'll map these to the standard logging module's levels
class LogLevel(Enum):
    TRACE = logging.DEBUG - 1 # Custom level, lower than DEBUG
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARN = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL

    def to_logging_level(self):
        if self.value == logging.DEBUG - 1: # TRACE
            return logging.DEBUG # Map TRACE to DEBUG for standard logging
        return self.value

# 3. LoggerConfig: Configuration struct controlling all behavior parameters
class LoggerConfig:
    def __init__(self,
                 min_level: LogLevel = LogLevel.INFO,
                 low_frequency_threshold: int = 5, # logs per second
                 high_frequency_threshold: int = 100, # logs per second
                 max_bytes_per_second: int = 128 * 1024, # 128KB
                 max_bytes_per_file: int = 512 * 1024, # 512KB
                 base_sampling_rate: float = 0.1, # 10%
                 log_file_path: str = "adaptive_sampling.log"):
        self.min_level = min_level
        self.low_frequency_threshold = low_frequency_threshold
        self.high_frequency_threshold = high_frequency_threshold
        self.max_bytes_per_second = max_bytes_per_second
        self.max_bytes_per_file = max_bytes_per_file
        self.base_sampling_rate = base_sampling_rate
        self.log_file_path = log_file_path

# 4. LogStats: Per-location statistics tracking
class LogStats:
    def __init__(self):
        self.call_count = 0
        self.last_log_time = time.time()
        self.sampling_rate = 1.0 # Start with 100% sampling
        self.last_second_bytes = 0
        self.last_second_timestamp = time.time()

    def update_call_count(self):
        self.call_count += 1

    def calculate_sampling_rate(self, config: LoggerConfig):
        # Simple adaptive rate calculation based on frequency
        frequency = self.call_count / (time.time() - self.last_log_time + 1e-9) # calls per second
        
        if frequency < config.low_frequency_threshold:
            self.sampling_rate = 1.0 # High rate for low frequency
        elif frequency > config.high_frequency_threshold:
            self.sampling_rate = config.base_sampling_rate / (frequency / config.high_frequency_threshold)
            self.sampling_rate = max(self.sampling_rate, 0.01) # Minimum 1% sampling
        else:
            # Linear interpolation for medium frequency
            self.sampling_rate = 1.0 - (frequency - config.low_frequency_threshold) / \
                                 (config.high_frequency_threshold - config.low_frequency_threshold) * \
                                 (1.0 - config.base_sampling_rate)
            self.sampling_rate = max(self.sampling_rate, config.base_sampling_rate)
        
        self.last_log_time = time.time()
        self.call_count = 0 # Reset for next interval

# 5. AdaptiveLogger: Main logger implementation with thread-safe operations
class AdaptiveLogger:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super(AdaptiveLogger, cls).__new__(cls)
        return cls._instance

    def __init__(self, config: LoggerConfig = None):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self.config = config if config else LoggerConfig()
            self.log_stats: defaultdict[str, LogStats] = defaultdict(LogStats)
            self.global_bytes_per_second = 0
            self.last_second_global_timestamp = time.time()
            self.file_handler = self._setup_file_handler()
            self.logger = logging.getLogger("AdaptiveLogger")
            self.logger.setLevel(logging.DEBUG) # Handle all levels internally
            self.logger.addHandler(self.file_handler)
            self.logger.propagate = False # Prevent logs from going to root logger

            # Custom TRACE level
            logging.addLevelName(LogLevel.TRACE.value, "TRACE")
            
            self.function_filters = {} # { "module.function_name": True/False }
            self.category_filters = {} # { LogCategory.COMPUTATION: True/False }
            self.class_filters = {} # { "module.ClassName": True/False }

    def _setup_file_handler(self):
        # Ensure log directory exists
        log_dir = os.path.dirname(self.config.log_file_path)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)

        handler = logging.FileHandler(self.config.log_file_path)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        return handler

    def _rotate_log_file(self):
        if os.path.exists(self.config.log_file_path) and \
           os.path.getsize(self.config.log_file_path) > self.config.max_bytes_per_file:
            
            self.file_handler.close()
            self.logger.removeHandler(self.file_handler)

            timestamp = time.strftime("%Y%m%d-%H%M%S")
            new_log_path = f"{self.config.log_file_path}.{timestamp}"
            os.rename(self.config.log_file_path, new_log_path)
            
            self.file_handler = self._setup_file_handler()
            self.logger.addHandler(self.file_handler)

    def _get_location_key(self):
        # Determine the actual caller's module, class, and function
        frame = inspect.currentframe()
        # Go up the stack until we find a frame outside of this logging utility
        # and outside of the standard logging module itself.
        while frame:
            module_name = frame.f_globals.get('__name__', '')
            if 'niche_logging' not in module_name and 'logging' not in module_name:
                break
            frame = frame.f_back

        if frame:
            module_name = frame.f_globals.get('__name__', '__main__')
            func_name = frame.f_code.co_name
            
            # If the module is run as __main__, use the filename as the base name
            if module_name == '__main__':
                base_name, _ = os.path.splitext(os.path.basename(frame.f_code.co_filename))
                module_name = base_name

            class_name = None
            if 'self' in frame.f_locals:
                class_name = frame.f_locals['self'].__class__.__name__
            elif 'cls' in frame.f_locals:
                class_name = frame.f_locals['cls'].__name__

            if class_name:
                return f"{module_name}.{class_name}.{func_name}"
            elif func_name != '<module>':
                return f"{module_name}.{func_name}"
            else:
                return module_name
        return "unknown_location"

    def _check_filters(self, level: LogLevel, category: LogCategory, location_key: str):
        # Level-based filtering
        if level.value < self.config.min_level.value:
            return False

        # Category-based filtering
        if category in self.category_filters and not self.category_filters[category]:
            return False

        # Function-based filtering
        # location_key is typically "module.function" or "module.Class.function"
        parts = location_key.split('.')
        func_name = parts[-1]
        module_name = ".".join(parts[:-1]) if len(parts) > 1 else parts
        class_name = None
        
        if len(parts) > 2: # Likely "module.Class.function"
            class_name = parts[-2] # Assuming class name is second to last

        # Check specific function filter (e.g., "my_module.MyClass.my_method")
        if location_key in self.function_filters and not self.function_filters[location_key]:
            return False
        
        # Check module.function filter (e.g., "my_module.my_function")
        if len(parts) == 2 and f"{module_name}.{func_name}" in self.function_filters and not self.function_filters[f"{module_name}.{func_name}"]:
            return False

        # Class-based filtering (e.g., "my_module.MyClass")
        if class_name:
            class_key = f"{module_name}.{class_name}"
            if class_key in self.class_filters and not self.class_filters[class_key]:
                return False


        return True

    def log(self, level: LogLevel, category: LogCategory, message: str, *args, **kwargs):
        location_key = self._get_location_key()

        # Debug prints for filter checking
        print(f"Checking log: level={level.name}, category={category.name}, location={location_key}")
        print(f"  Config min_level: {self.config.min_level.name}, Log level value: {level.value}")
        print(f"  Category filters: {self.category_filters}")
        print(f"  Function filters: {self.function_filters}")
        print(f"  Class filters: {self.class_filters}")

        if not self._check_filters(level, category, location_key):
            print(f"  Log filtered out by _check_filters.")
            return

        with self._lock:
            stats = self.log_stats[location_key]
            stats.update_call_count()
            stats.calculate_sampling_rate(self.config)

            # Apply adaptive sampling
            if random.random() > stats.sampling_rate:
                return

            # Rate limiting (bytes per second)
            current_time = time.time()
            if current_time - self.last_second_global_timestamp >= 1:
                self.global_bytes_per_second = 0
                self.last_second_global_timestamp = current_time

            log_entry = f"[{category.value}] {message}"
            log_size = len(log_entry.encode('utf-8')) # Estimate size in bytes

            if self.global_bytes_per_second + log_size > self.config.max_bytes_per_second:
                return # Drop log due to rate limit

            self.global_bytes_per_second += log_size

            # File rotation check
            self._rotate_log_file()

            # Log the message using the standard logger
            self.logger.log(level.to_logging_level(), log_entry, *args, **kwargs)

    def trace(self, category: LogCategory, message: str, *args, **kwargs):
        self.log(LogLevel.TRACE, category, message, *args, **kwargs)

    def debug(self, category: LogCategory, message: str, *args, **kwargs):
        self.log(LogLevel.DEBUG, category, message, *args, **kwargs)

    def info(self, category: LogCategory, message: str, *args, **kwargs):
        self.log(LogLevel.INFO, category, message, *args, **kwargs)

    def warn(self, category: LogCategory, message: str, *args, **kwargs):
        self.log(LogLevel.WARN, category, message, *args, **kwargs)

    def error(self, category: LogCategory, message: str, *args, **kwargs):
        self.log(LogLevel.ERROR, category, message, *args, **kwargs)

    def critical(self, category: LogCategory, message: str, *args, **kwargs):
        self.log(LogLevel.CRITICAL, category, message, *args, **kwargs)

    def set_function_filter(self, function_key: str, enabled: bool):
        """
        Set a filter for a specific function.
        function_key can be "module.function_name" or "module.ClassName.function_name".
        """
        with self._lock:
            self.function_filters[function_key] = enabled

    def set_category_filter(self, category: LogCategory, enabled: bool):
        """
        Set a filter for a specific log category.
        """
        with self._lock:
            self.category_filters[category] = enabled

    def set_class_filter(self, class_key: str, enabled: bool):
        """
        Set a filter for a specific class.
        class_key can be "module.ClassName".
        """
        with self._lock:
            self.class_filters[class_key] = enabled

    def get_runtime_statistics(self):
        """
        Returns current logging statistics for monitoring.
        """
        with self._lock:
            stats_summary = {
                "global_bytes_per_second": self.global_bytes_per_second,
                "last_second_global_timestamp": self.last_second_global_timestamp,
                "location_stats": {
                    loc: {
                        "call_count": s.call_count,
                        "sampling_rate": s.sampling_rate,
                        "last_log_time": s.last_log_time
                    } for loc, s in self.log_stats.items()
                }
            }
            return stats_summary
