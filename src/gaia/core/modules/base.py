"""Abstract base class defining the GAIA module contract."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from threading import Lock
from types import MappingProxyType

from gaia.core.context import ExecutionContext
from gaia.core.contracts import ANY, DataContract
from gaia.core.models.metadata import ModuleMetadata
from gaia.core.models.options import ModuleOption
from gaia.core.models.results import ModuleResult, ValidationResult


class BaseModule(ABC):
    """Abstract base class for all specialized GAIA modules."""

    def __init__(self, config: Mapping[str, object]) -> None:
        """Initialize a module with an isolated, read-only configuration."""

        if not isinstance(config, Mapping):
            raise TypeError("'config' must be a mapping.")

        normalized_config = dict(config)

        for key in normalized_config:
            if not isinstance(key, str):
                raise TypeError("Every configuration key must be a string.")

        self._config = MappingProxyType(normalized_config)
        self._execution_context: ExecutionContext | None = None
        self._execution_lock = Lock()

    @property
    def config(self) -> Mapping[str, object]:
        """Return the module's read-only configuration."""
        return self._config

    @property
    def execution_context(self) -> ExecutionContext | None:
        """Return the context assigned for the active execution."""
        return self._execution_context

    def _set_execution_context(self, context: ExecutionContext | None) -> None:
        """Set or clear the context owned by the execution engine."""
        self._execution_context = context

    def _set_normalized_config(self, config: Mapping[str, object]) -> None:
        """Replace the instance configuration with validated normalized values."""
        normalized = dict(config)
        if not all(isinstance(key, str) for key in normalized):
            raise TypeError("Every configuration key must be a string.")
        self._config = MappingProxyType(normalized)

    def _try_acquire_execution(self) -> bool:
        """Acquire instance-level execution ownership across engine instances."""
        return self._execution_lock.acquire(blocking=False)

    def _release_execution(self) -> None:
        """Release instance-level execution ownership."""
        self._execution_lock.release()

    @classmethod
    def get_input_contract(cls) -> DataContract:
        """Return the module's accepted input contract."""
        return ANY

    @classmethod
    def get_output_contract(cls) -> DataContract:
        """Return the module's produced output contract."""
        return ANY

    @classmethod
    @abstractmethod
    def get_metadata(cls) -> ModuleMetadata:
        """Return metadata describing the module."""

    @classmethod
    @abstractmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        """Return the configuration options declared by the module."""

    @abstractmethod
    def validate(self) -> ValidationResult:
        """Validate module-specific configuration and requirements."""

    @abstractmethod
    def prepare(self) -> None:
        """Prepare resources required for module execution."""

    @abstractmethod
    def run(self) -> ModuleResult:
        """Execute the module and return its result."""

    @abstractmethod
    def cleanup(self) -> None:
        """Release module resources safely and idempotently."""
