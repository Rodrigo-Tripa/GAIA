"""Abstract base class defining the GAIA module contract."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from types import MappingProxyType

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

    @property
    def config(self) -> Mapping[str, object]:
        """Return the module's read-only configuration."""
        return self._config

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
