class ContextManager:
    """Manages the conversational context and history for LLM interactions.
    Ensures that crucial story and plot design elements are consistently available.
    """

    def __init__(self):
        self.history: list[dict[str, str]] = []
        self.permanent_context: dict[str, str] = {} # For story design, plot design etc.

    def add_permanent_context(self, key: str, value: str):
        """Adds or updates a permanent context item."""
        self.permanent_context[key] = value

    def add_message(self, role: str, content: str):
        """Adds a new message to the history."""
        self.history.append({"role": role, "content": content})

    def get_full_context(self, current_prompt_content: str = "") -> list[dict[str, str]]:
        """Returns the full context including permanent items and conversation history.
        Optionally prepends a current prompt content for a single turn.
        """
        full_context = []
        # Add permanent context first (e.g., story design, plot design)
        for key, value in self.permanent_context.items():
            full_context.append({"role": "system", "content": f"{key}:\n{value}"})

        # Add historical messages
        full_context.extend(self.history)

        # Add current prompt content if provided, typically as a user message
        if current_prompt_content:
            full_context.append({"role": "user", "content": current_prompt_content})

        return full_context

    def clear_history(self):
        """Clears the transient conversation history, but keeps permanent context."""
        self.history = []

    def reset_all(self):
        """Clears all history and permanent context."""
        self.history = []
        self.permanent_context = {}