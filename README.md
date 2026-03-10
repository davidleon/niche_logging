# Niche Logging

A dynamic logging system for Python applications with context-aware logger naming and conversation context management.

## Features

- **Dynamic Logger Naming**: Automatically determines logger names based on calling context (module, class, function)
- **Configurable Logging**: Supports YAML-based logging configuration
- **Function Call Logging**: Provides a decorator to log function entry/exit and arguments
- **Conversation Context Management**: Manages conversational context and history for LLM interactions

## Installation

```bash
pip install niche_logging
```

## Usage

### Dynamic Logger

```python
from niche_logging import NicheLogger, setup_logging

# Set up logging configuration
setup_logging()

# The logger will automatically determine the correct name based on calling context
logger = NicheLogger("default")
logger.info("This message will be logged with dynamic context-based name")
```

### Function Call Logging

```python
from niche_logging import log_function_call
import logging

@log_function_call()
def my_function(x, y):
    return x + y

my_function(1, 2)  # This will log entry/exit automatically
```

### Conversation Context Management

```python
from niche_logging import ContextManager

# Create a context manager
context = ContextManager()

# Add permanent context (e.g., story design, plot design)
context.add_permanent_context("story_design", "A tale of adventure")

# Add messages to history
context.add_message("user", "What should happen next?")
context.add_message("assistant", "The hero discovers a hidden treasure")

# Get full context including permanent items and history
full_context = context.get_full_context()
```

## Configuration

Create a `logging_config.yaml` file to customize logging behavior:

```yaml
version: 1
formatters:
  default:
    format: '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
handlers:
  console:
    class: logging.StreamHandler
    formatter: default
    level: DEBUG
loggers:
  '':
    level: DEBUG
    handlers: [console]
```