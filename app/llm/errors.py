class LLMError(Exception):
    pass


class LLMUnavailableError(LLMError):
    pass


class LLMBudgetExceededError(LLMError):
    pass


class LLMValidationError(LLMError):
    pass
