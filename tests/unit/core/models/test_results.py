"""Unit tests for GAIA module validation and execution results."""

from dataclasses import FrozenInstanceError
from types import MappingProxyType

import pytest

from gaia.core.models.results import ModuleResult, ValidationResult


@pytest.fixture
def valid_validation_result() -> ValidationResult:
    """Provide a valid validation result."""

    return ValidationResult(
        valid=True,
        errors=(),
        warnings=("Module uses a deprecated API.",),
    )


@pytest.fixture
def valid_module_result() -> ModuleResult:
    """Provide a valid module execution result."""

    return ModuleResult(
        success=True,
        data={"detected": 3},
        message="Execution completed successfully.",
        metadata={
            "execution_time": 1.25,
            "module_id": "network.anomaly_detection",
        },
    )


def test_validation_result_creation(
    valid_validation_result: ValidationResult,
) -> None:
    """A valid validation result should be created successfully."""

    assert valid_validation_result.valid is True
    assert valid_validation_result.errors == ()
    assert valid_validation_result.warnings == (
        "Module uses a deprecated API.",
    )


def test_validation_result_accepts_errors() -> None:
    """An invalid validation result should accept error messages."""

    result = ValidationResult(
        valid=False,
        errors=("Missing required dependency.",),
    )

    assert result.valid is False
    assert result.errors == ("Missing required dependency.",)


def test_validation_result_accepts_default_values() -> None:
    """Empty errors and warnings should be used by default."""

    result = ValidationResult(valid=True)

    assert result.errors == ()
    assert result.warnings == ()


def test_validation_result_is_immutable(
    valid_validation_result: ValidationResult,
) -> None:
    """Validation result fields must not be modified after initialization."""

    with pytest.raises(FrozenInstanceError):
        valid_validation_result.valid = False  # type: ignore[misc]


@pytest.mark.parametrize("value", [None, 1, 0, "true", [], {}])
def test_validation_result_rejects_invalid_valid_types(
    value: object,
) -> None:
    """The valid field must be a boolean."""

    with pytest.raises(TypeError):
        ValidationResult(valid=value)


@pytest.mark.parametrize("field", ["errors", "warnings"])
@pytest.mark.parametrize("value", [None, [], {}, "error", ["error"]])
def test_validation_result_rejects_invalid_message_collections(
    field: str,
    value: object,
) -> None:
    """Errors and warnings must be tuples."""

    values = {
        "valid": False,
        "errors": (),
        "warnings": (),
    }

    values[field] = value

    with pytest.raises(TypeError):
        ValidationResult(**values)


@pytest.mark.parametrize("field", ["errors", "warnings"])
@pytest.mark.parametrize("message", [None, 123, True, [], {}])
def test_validation_result_rejects_non_string_messages(
    field: str,
    message: object,
) -> None:
    """Every error and warning message must be a string."""

    values = {
        "valid": False,
        "errors": (),
        "warnings": (),
    }

    values[field] = (message,)

    with pytest.raises(TypeError):
        ValidationResult(**values)


def test_validation_result_rejects_errors_when_valid() -> None:
    """A valid result cannot contain validation errors."""

    with pytest.raises(ValueError):
        ValidationResult(
            valid=True,
            errors=("Missing required dependency.",),
        )


def test_validation_result_accepts_warnings_when_valid() -> None:
    """A valid result may contain warnings."""

    result = ValidationResult(
        valid=True,
        warnings=("Deprecated configuration detected.",),
    )

    assert result.valid is True
    assert result.warnings == (
        "Deprecated configuration detected.",
    )


def test_module_result_creation(
    valid_module_result: ModuleResult,
) -> None:
    """A valid module result should be created successfully."""

    assert valid_module_result.success is True
    assert valid_module_result.data == {"detected": 3}
    assert valid_module_result.message == (
        "Execution completed successfully."
    )
    assert valid_module_result.metadata == {
        "execution_time": 1.25,
        "module_id": "network.anomaly_detection",
    }


def test_module_result_accepts_default_values() -> None:
    """Default execution result values should be preserved."""

    result = ModuleResult(success=True)

    assert result.data is None
    assert result.message == ""
    assert result.metadata == {}


def test_module_result_accepts_failed_execution() -> None:
    """A failed execution result should be represented correctly."""

    result = ModuleResult(
        success=False,
        message="Module execution failed.",
    )

    assert result.success is False
    assert result.message == "Module execution failed."


def test_module_result_accepts_arbitrary_data() -> None:
    """The data field should preserve arbitrary Python objects."""

    data = {"results": [1, 2, 3]}

    result = ModuleResult(
        success=True,
        data=data,
    )

    assert result.data is data


def test_module_result_is_immutable(
    valid_module_result: ModuleResult,
) -> None:
    """Module result fields must not be modified after initialization."""

    with pytest.raises(FrozenInstanceError):
        valid_module_result.success = False  # type: ignore[misc]


@pytest.mark.parametrize("value", [None, 1, 0, "true", [], {}])
def test_module_result_rejects_invalid_success_types(
    value: object,
) -> None:
    """The success field must be a boolean."""

    with pytest.raises(TypeError):
        ModuleResult(success=value)


@pytest.mark.parametrize("message", [None, 123, True, [], {}])
def test_module_result_rejects_invalid_message_types(
    message: object,
) -> None:
    """The message field must be a string."""

    with pytest.raises(TypeError):
        ModuleResult(
            success=True,
            message=message,
        )


@pytest.mark.parametrize(
    "metadata",
    [[], (), "metadata", 123, True],
)
def test_module_result_rejects_invalid_metadata_types(
    metadata: object,
) -> None:
    """Metadata must be a mapping or None."""

    with pytest.raises(TypeError):
        ModuleResult(
            success=True,
            metadata=metadata,
        )


@pytest.mark.parametrize("key", [1, True, None, ("key",)])
def test_module_result_rejects_non_string_metadata_keys(
    key: object,
) -> None:
    """Every metadata key must be a string."""

    with pytest.raises(TypeError):
        ModuleResult(
            success=True,
            metadata={key: "value"},
        )


def test_module_result_metadata_is_immutable(
    valid_module_result: ModuleResult,
) -> None:
    """Metadata must not be modified after initialization."""

    assert isinstance(valid_module_result.metadata, MappingProxyType)

    with pytest.raises(TypeError):
        valid_module_result.metadata["new_key"] = "value"  # type: ignore[index]


def test_module_result_metadata_is_defensively_copied() -> None:
    """Changes to the original mapping must not affect stored metadata."""

    original_metadata = {
        "module_id": "network.anomaly_detection",
    }

    result = ModuleResult(
        success=True,
        metadata=original_metadata,
    )

    original_metadata["module_id"] = "modified"
    original_metadata["new_key"] = "value"

    assert result.metadata == {
        "module_id": "network.anomaly_detection",
    }


def test_module_result_accepts_mapping_proxy() -> None:
    """An existing read-only mapping should be accepted."""

    metadata = MappingProxyType({
        "module_id": "network.anomaly_detection",
    })

    result = ModuleResult(
        success=True,
        metadata=metadata,
    )

    assert result.metadata == metadata
    assert result.metadata is not metadata


def test_module_result_preserves_metadata_values() -> None:
    """Metadata values should remain unchanged after initialization."""

    nested_data = {"detected": [1, 2, 3]}

    result = ModuleResult(
        success=True,
        metadata={
            "nested": nested_data,
            "execution_time": 1.25,
        },
    )

    assert result.metadata["nested"] is nested_data
    assert result.metadata["execution_time"] == 1.25


def test_module_result_accepts_empty_metadata() -> None:
    """An empty mapping should be accepted and protected."""

    result = ModuleResult(
        success=True,
        metadata={},
    )

    assert isinstance(result.metadata, MappingProxyType)
    assert result.metadata == {}
