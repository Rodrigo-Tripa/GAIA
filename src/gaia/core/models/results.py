"""Result models for GAIA module validation and execution."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Immutable result produced by module validation."""

    valid: bool
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Validate and normalize the validation result."""

        if type(self.valid) is not bool:
            raise TypeError("'valid' must be a boolean.")

        if not isinstance(self.errors, tuple):
            raise TypeError("'errors' must be a tuple.")

        if not isinstance(self.warnings, tuple):
            raise TypeError("'warnings' must be a tuple.")

        for field_name, messages in (
            ("errors", self.errors),
            ("warnings", self.warnings),
        ):
            for message in messages:
                if not isinstance(message, str):
                    raise TypeError(
                        f"Every item in '{field_name}' must be a string."
                    )

        if self.valid and self.errors:
            raise ValueError(
                "A valid result cannot contain validation errors."
            )


@dataclass(frozen=True, slots=True)
class ModuleResult:
    """Immutable result produced by module execution."""

    success: bool
    data: object = None
    message: str = ""
    metadata: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        """Validate and protect the execution result."""

        if type(self.success) is not bool:
            raise TypeError("'success' must be a boolean.")

        if not isinstance(self.message, str):
            raise TypeError("'message' must be a string.")

        if self.metadata is None:
            normalized_metadata: dict[str, object] = {}
        elif isinstance(self.metadata, Mapping):
            normalized_metadata = dict(self.metadata)
        else:
            raise TypeError("'metadata' must be a mapping or None.")

        for key in normalized_metadata:
            if not isinstance(key, str):
                raise TypeError("Every metadata key must be a string.")

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(normalized_metadata),
        )
