"""Module registry for GAIA Core."""

from inspect import isabstract

from gaia.core.models.metadata import ModuleMetadata
from gaia.core.modules.base import BaseModule


class ModuleRegistry:
    """Register and manage available GAIA module classes."""

    def __init__(self, api_version: str) -> None:
        """Initialize the registry with its supported API version."""

        if not isinstance(api_version, str):
            raise TypeError("'api_version' must be a string.")

        if not api_version.strip():
            raise ValueError("'api_version' cannot be empty.")

        self._api_version = api_version
        self._modules: dict[str, type[BaseModule]] = {}

    @property
    def api_version(self) -> str:
        """Return the API version supported by the registry."""
        return self._api_version

    def register(self, module_class: type[BaseModule]) -> None:
        """Register a concrete module class."""

        if not isinstance(module_class, type):
            raise TypeError("'module_class' must be a class.")

        if not issubclass(module_class, BaseModule):
            raise TypeError("'module_class' must inherit from BaseModule.")

        if isabstract(module_class):
            raise TypeError("Abstract module classes cannot be registered.")

        metadata = module_class.get_metadata()

        if not isinstance(metadata, ModuleMetadata):
            raise TypeError("'get_metadata()' must return a ModuleMetadata instance.")

        if metadata.api_version != self._api_version:
            raise ValueError(
                f"Module '{metadata.id}' uses API version "
                f"'{metadata.api_version}', but the registry supports "
                f"'{self._api_version}'."
            )

        if metadata.id in self._modules:
            raise ValueError(f"A module with ID '{metadata.id}' is already registered.")

        self._modules[metadata.id] = module_class

    def unregister(self, module_id: str) -> None:
        """Remove a registered module by its identifier."""

        if not isinstance(module_id, str):
            raise TypeError("'module_id' must be a string.")

        try:
            del self._modules[module_id]
        except KeyError:
            raise KeyError(f"No module with ID '{module_id}' is registered.") from None

    def get(self, module_id: str) -> type[BaseModule]:
        """Retrieve a registered module class by its identifier."""

        if not isinstance(module_id, str):
            raise TypeError("'module_id' must be a string.")

        try:
            return self._modules[module_id]
        except KeyError:
            raise KeyError(f"No module with ID '{module_id}' is registered.") from None

    def list_modules(self) -> tuple[type[BaseModule], ...]:
        """Return all registered module classes."""

        return tuple(self._modules.values())

    def get_metadata(self, module_id: str) -> ModuleMetadata:
        """Return metadata for a registered module."""
        return self.get(module_id).get_metadata()

    def list_ids(self) -> tuple[str, ...]:
        """Return registered stable module identifiers."""
        return tuple(self._modules)

    def __len__(self) -> int:
        """Return the number of registered modules."""
        return len(self._modules)

    def __contains__(self, module_id: object) -> bool:
        """Check whether a module identifier is registered."""
        return module_id in self._modules
