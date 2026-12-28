"""Metadata definitions for GAIA modules."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ModuleMetadata:
    """Immutable metadata describing a GAIA module."""

    id: str
    name: str
    version: str
    description: str
    author: str
    category: str
    api_version: str

    def __post_init__(self) -> None:
        """Validate metadata fields after initialization."""

        for field_name, value in (
            ("id", self.id),
            ("name", self.name),
            ("version", self.version),
            ("description", self.description),
            ("author", self.author),
            ("category", self.category),
            ("api_version", self.api_version),
        ):
            if not isinstance(value, str):
                raise TypeError(
                    f"'{field_name}' must be a string, "
                    f"got {type(value).__name__}."
                )

            if not value.strip():
                raise ValueError(
                    f"'{field_name}' cannot be empty or contain only whitespace."
                )
