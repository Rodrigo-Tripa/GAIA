"""Unit tests for GAIA module metadata."""

from dataclasses import FrozenInstanceError

import pytest

from gaia.core.models.metadata import ModuleMetadata


@pytest.fixture
def valid_metadata() -> ModuleMetadata:
    """Provide valid module metadata for testing."""

    return ModuleMetadata(
        id="network.anomaly_detection",
        name="Network Anomaly Detection",
        version="1.0.0",
        description="Detects abnormal patterns in network traffic.",
        author="GAIA Development Team",
        category="network-analysis",
        api_version="1.0",
    )


def test_metadata_creation(valid_metadata: ModuleMetadata) -> None:
    """Metadata should be created with valid values."""

    assert valid_metadata.id == "network.anomaly_detection"
    assert valid_metadata.name == "Network Anomaly Detection"
    assert valid_metadata.version == "1.0.0"
    assert valid_metadata.description == (
        "Detects abnormal patterns in network traffic."
    )
    assert valid_metadata.author == "GAIA Development Team"
    assert valid_metadata.category == "network-analysis"
    assert valid_metadata.api_version == "1.0"


def test_metadata_is_immutable(valid_metadata: ModuleMetadata) -> None:
    """Metadata fields must not be modified after initialization."""

    with pytest.raises(FrozenInstanceError):
        valid_metadata.name = "Modified Name"  # type: ignore[misc]


@pytest.mark.parametrize(
    "field",
    [
        "id",
        "name",
        "version",
        "description",
        "author",
        "category",
        "api_version",
    ],
)
@pytest.mark.parametrize("value", ["", "   ", "\t", "\n"])
def test_metadata_rejects_empty_fields(field: str, value: str) -> None:
    """Metadata must reject empty or whitespace-only fields."""

    values = {
        "id": "network.anomaly_detection",
        "name": "Network Anomaly Detection",
        "version": "1.0.0",
        "description": "Detects abnormal patterns.",
        "author": "GAIA Development Team",
        "category": "network-analysis",
        "api_version": "1.0",
    }

    values[field] = value

    with pytest.raises(ValueError):
        ModuleMetadata(**values)


@pytest.mark.parametrize(
    "field",
    [
        "id",
        "name",
        "version",
        "description",
        "author",
        "category",
        "api_version",
    ],
)
@pytest.mark.parametrize("value", [None, 123, True, [], {}])
def test_metadata_rejects_invalid_types(field: str, value: object) -> None:
    """Metadata must reject values that are not strings."""

    values = {
        "id": "network.anomaly_detection",
        "name": "Network Anomaly Detection",
        "version": "1.0.0",
        "description": "Detects abnormal patterns.",
        "author": "GAIA Development Team",
        "category": "network-analysis",
        "api_version": "1.0",
    }

    values[field] = value

    with pytest.raises(TypeError):
        ModuleMetadata(**values)


def test_metadata_preserves_original_values(
    valid_metadata: ModuleMetadata,
) -> None:
    """Metadata must preserve values without silently modifying them."""

    assert valid_metadata.id == "network.anomaly_detection"
    assert valid_metadata.name == "Network Anomaly Detection"
    assert valid_metadata.category == "network-analysis"
