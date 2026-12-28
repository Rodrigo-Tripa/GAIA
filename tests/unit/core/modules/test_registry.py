"""Unit tests for the GAIA ModuleRegistry."""

from abc import abstractmethod

import pytest

from gaia.core.models.metadata import ModuleMetadata
from gaia.core.modules import BaseModule
from gaia.core.modules.registry import ModuleRegistry


class ConcreteModule(BaseModule):
    """Concrete module used for registry tests."""

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="test.module",
            name="Test Module",
            version="1.0.0",
            description="A module used for registry testing.",
            author="GAIA",
            category="testing",
            api_version="1.0",
        )

    @classmethod
    def get_options(cls):
        return ()

    def validate(self):
        raise NotImplementedError

    def prepare(self):
        raise NotImplementedError

    def run(self):
        raise NotImplementedError

    def cleanup(self):
        raise NotImplementedError


class AnotherModule(ConcreteModule):
    """Module with a distinct identifier."""

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="test.another",
            name="Another Module",
            version="1.0.0",
            description="Another module used for registry testing.",
            author="GAIA",
            category="testing",
            api_version="1.0",
        )


class IncompatibleModule(ConcreteModule):
    """Module using an incompatible API version."""

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        metadata = super().get_metadata()

        return ModuleMetadata(
            id=metadata.id,
            name=metadata.name,
            version=metadata.version,
            description=metadata.description,
            author=metadata.author,
            category=metadata.category,
            api_version="2.0",
        )


class AbstractModule(ConcreteModule):
    """Abstract module used to test registration restrictions."""

    @abstractmethod
    def additional_operation(self) -> None:
        """Define an additional abstract operation."""


def test_registry_initialization() -> None:
    registry = ModuleRegistry(api_version="1.0")

    assert registry.api_version == "1.0"
    assert len(registry) == 0


@pytest.mark.parametrize("api_version", ["", " ", None, 1])
def test_registry_rejects_invalid_api_version(
    api_version: object,
) -> None:
    with pytest.raises((TypeError, ValueError)):
        ModuleRegistry(api_version=api_version)  # type: ignore[arg-type]


def test_register_module() -> None:
    registry = ModuleRegistry(api_version="1.0")

    registry.register(ConcreteModule)

    assert len(registry) == 1
    assert "test.module" in registry


def test_register_multiple_modules() -> None:
    registry = ModuleRegistry(api_version="1.0")

    registry.register(ConcreteModule)
    registry.register(AnotherModule)

    assert len(registry) == 2


def test_register_rejects_non_class() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(TypeError, match="must be a class"):
        registry.register("invalid")  # type: ignore[arg-type]


def test_register_rejects_non_module_class() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(TypeError, match="inherit from BaseModule"):
        registry.register(dict)  # type: ignore[arg-type]


def test_register_rejects_abstract_module() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(TypeError, match="Abstract module"):
        registry.register(AbstractModule)


def test_register_rejects_duplicate_identifier() -> None:
    registry = ModuleRegistry(api_version="1.0")

    registry.register(ConcreteModule)

    with pytest.raises(ValueError, match="already registered"):
        registry.register(ConcreteModule)


def test_register_rejects_incompatible_api_version() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(ValueError, match="API version"):
        registry.register(IncompatibleModule)


def test_get_registered_module() -> None:
    registry = ModuleRegistry(api_version="1.0")
    registry.register(ConcreteModule)

    result = registry.get("test.module")

    assert result is ConcreteModule


def test_get_rejects_unknown_identifier() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(KeyError, match="No module"):
        registry.get("unknown.module")


def test_get_rejects_non_string_identifier() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(TypeError, match="must be a string"):
        registry.get(123)  # type: ignore[arg-type]


def test_unregister_module() -> None:
    registry = ModuleRegistry(api_version="1.0")
    registry.register(ConcreteModule)

    registry.unregister("test.module")

    assert len(registry) == 0
    assert "test.module" not in registry


def test_unregister_rejects_unknown_identifier() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(KeyError, match="No module"):
        registry.unregister("unknown.module")


def test_unregister_rejects_non_string_identifier() -> None:
    registry = ModuleRegistry(api_version="1.0")

    with pytest.raises(TypeError, match="must be a string"):
        registry.unregister(123)  # type: ignore[arg-type]


def test_list_modules_returns_tuple() -> None:
    registry = ModuleRegistry(api_version="1.0")
    registry.register(ConcreteModule)
    registry.register(AnotherModule)

    modules = registry.list_modules()

    assert isinstance(modules, tuple)
    assert modules == (ConcreteModule, AnotherModule)


def test_list_modules_returns_independent_snapshot() -> None:
    registry = ModuleRegistry(api_version="1.0")
    registry.register(ConcreteModule)

    modules = registry.list_modules()
    registry.unregister("test.module")

    assert modules == (ConcreteModule,)
    assert registry.list_modules() == ()


def test_contains_registered_identifier() -> None:
    registry = ModuleRegistry(api_version="1.0")
    registry.register(ConcreteModule)

    assert "test.module" in registry
    assert "unknown.module" not in registry
