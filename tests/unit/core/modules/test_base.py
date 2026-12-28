"""Unit tests for the GAIA BaseModule abstraction."""

from collections import UserDict
from collections.abc import Mapping

import pytest

from gaia.core.models.metadata import ModuleMetadata
from gaia.core.models.options import ModuleOption
from gaia.core.models.results import ModuleResult, ValidationResult
from gaia.core.modules.base import BaseModule


class ConcreteModule(BaseModule):
    """Concrete implementation used to test the BaseModule contract."""

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="test.module",
            name="Test Module",
            version="1.0.0",
            description="A module used for testing.",
            author="GAIA",
            category="testing",
            api_version="1.0",
        )

    @classmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        return (
            ModuleOption(
                name="threshold",
                description="Detection threshold.",
                option_type=float,
                required=False,
                default=0.5,
                minimum=0.0,
                maximum=1.0,
            ),
        )

    def validate(self) -> ValidationResult:
        return ValidationResult(valid=True)

    def prepare(self) -> None:
        pass

    def run(self) -> ModuleResult:
        return ModuleResult(success=True, message="Execution completed.")

    def cleanup(self) -> None:
        pass


def test_base_module_is_abstract() -> None:
    """Ensure BaseModule cannot be instantiated directly."""

    with pytest.raises(TypeError):
        BaseModule(config={})


def test_concrete_module_can_be_instantiated() -> None:
    """Ensure a concrete implementation can be instantiated."""

    module = ConcreteModule(config={})

    assert isinstance(module, BaseModule)


def test_config_accepts_mapping() -> None:
    """Ensure configuration accepts Mapping implementations."""

    config = UserDict({"threshold": 0.75})
    module = ConcreteModule(config=config)

    assert isinstance(module.config, Mapping)
    assert module.config["threshold"] == 0.75


def test_config_accepts_empty_mapping() -> None:
    """Ensure an empty mapping is a valid configuration."""

    module = ConcreteModule(config={})

    assert len(module.config) == 0


@pytest.mark.parametrize(
    "config",
    [
        None,
        [],
        (),
        "invalid",
        123,
    ],
)
def test_config_rejects_non_mapping_values(config: object) -> None:
    """Ensure configuration rejects values that are not mappings."""

    with pytest.raises(TypeError, match="'config' must be a mapping"):
        ConcreteModule(config=config)  # type: ignore[arg-type]


def test_config_rejects_non_string_keys() -> None:
    """Ensure configuration keys must be strings."""

    with pytest.raises(TypeError, match="configuration key must be a string"):
        ConcreteModule(config={1: "invalid"})  # type: ignore[dict-item]


def test_config_is_defensively_copied() -> None:
    """Ensure external changes do not affect module configuration."""

    original_config = {"threshold": 0.75}
    module = ConcreteModule(config=original_config)

    original_config["threshold"] = 0.9
    original_config["new_option"] = True

    assert module.config["threshold"] == 0.75
    assert "new_option" not in module.config


def test_config_is_read_only() -> None:
    """Ensure configuration cannot be modified through the public property."""

    module = ConcreteModule(config={"threshold": 0.75})

    with pytest.raises(TypeError):
        module.config["threshold"] = 0.9  # type: ignore[index]


def test_config_property_has_no_setter() -> None:
    """Ensure the public configuration property cannot be reassigned."""

    module = ConcreteModule(config={"threshold": 0.75})

    with pytest.raises(AttributeError):
        module.config = {"threshold": 0.9}  # type: ignore[misc]


def test_config_uses_shallow_immutability() -> None:
    """Ensure nested mutable values retain their original references."""

    nested_values = [1, 2, 3]
    module = ConcreteModule(config={"values": nested_values})

    nested_values.append(4)

    assert module.config["values"] == [1, 2, 3, 4]


def test_get_metadata_returns_module_metadata() -> None:
    """Ensure module metadata follows the expected contract."""

    metadata = ConcreteModule.get_metadata()

    assert isinstance(metadata, ModuleMetadata)
    assert metadata.id == "test.module"


def test_get_options_returns_module_options() -> None:
    """Ensure module options follow the expected contract."""

    options = ConcreteModule.get_options()

    assert isinstance(options, tuple)
    assert len(options) == 1
    assert isinstance(options[0], ModuleOption)
    assert options[0].name == "threshold"


def test_validate_returns_validation_result() -> None:
    """Ensure validation returns a ValidationResult."""

    module = ConcreteModule(config={})

    result = module.validate()

    assert isinstance(result, ValidationResult)
    assert result.valid is True


def test_prepare_can_be_called() -> None:
    """Ensure the preparation method is available."""

    module = ConcreteModule(config={})

    assert module.prepare() is None


def test_run_returns_module_result() -> None:
    """Ensure execution returns a ModuleResult."""

    module = ConcreteModule(config={})

    result = module.run()

    assert isinstance(result, ModuleResult)
    assert result.success is True


def test_cleanup_can_be_called_repeatedly() -> None:
    """Ensure cleanup implementations can support repeated calls."""

    module = ConcreteModule(config={})

    module.cleanup()
    module.cleanup()
