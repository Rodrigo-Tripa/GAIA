"""Framework-level execution exceptions."""


class GAIAError(Exception):
    """Base exception for GAIA Core operations."""


class LifecycleError(GAIAError):
    """Raised when a module lifecycle transition is invalid."""


class ConcurrentExecutionError(LifecycleError):
    """Raised when an instance is already participating in execution."""


class ConfigurationError(GAIAError):
    """Raised when generic or module configuration is invalid."""


class PipelineValidationError(GAIAError):
    """Raised when a pipeline or its contracts are invalid."""


class PreparationError(GAIAError):
    """Raised when module preparation fails."""


class ExecutionError(GAIAError):
    """Raised when module execution fails."""


class CleanupError(GAIAError):
    """Raised when module cleanup fails."""
