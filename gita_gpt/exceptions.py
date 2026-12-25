"""Exception types raised by GITA-GPT."""


class GitaGptError(Exception):
    """Base class for errors raised by this package."""


class ConfigError(GitaGptError):
    """The environment configuration is invalid."""


class DataError(GitaGptError):
    """The verse dataset is missing or malformed."""


class LLMError(GitaGptError):
    """The language model returned something unusable."""
