"""Configuration option definitions for GAIA modules."""

from dataclasses import dataclass
from typing import Final


class _MissingType:
    """Sentinel type representing an undefined default value."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "MISSING"


MISSING: Final = _MissingType()

OptionType = type[str] | type[int] | type[float] | type[bool]


@dataclass(frozen=True, slots=True)
class ModuleOption:
    """Immutable definition of a configurable module option."""

    name: str
    description: str
    option_type: OptionType
    required: bool = True
    default: object = MISSING
    allowed_values: tuple[object, ...] | None = None
    minimum: int | float | None = None
    maximum: int | float | None = None

    def __post_init__(self) -> None:
        """Validate option definition and its constraints."""

        self._validate_text_fields()
        self._validate_option_type()
        self._validate_required()
        self._validate_allowed_values()
        self._validate_numeric_bounds()
        self._validate_default()

    def _validate_text_fields(self) -> None:
        """Ensure textual fields contain valid strings."""

        for field_name, value in (
            ("name", self.name),
            ("description", self.description),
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

    def _validate_option_type(self) -> None:
        """Ensure the declared option type is supported."""

        supported_types = (str, int, float, bool)

        if self.option_type not in supported_types:
            raise TypeError(
                "'option_type' must be one of: str, int, float, bool."
            )

    def _validate_required(self) -> None:
        """Ensure required is a boolean."""

        if type(self.required) is not bool:
            raise TypeError("'required' must be a boolean.")

    def _validate_allowed_values(self) -> None:
        """Validate the collection of explicitly accepted values."""

        if self.allowed_values is None:
            return

        if not isinstance(self.allowed_values, tuple):
            raise TypeError("'allowed_values' must be a tuple or None.")

        if not self.allowed_values:
            raise ValueError("'allowed_values' cannot be empty.")

        for value in self.allowed_values:
            if type(value) is not self.option_type:
                raise TypeError(
                    "Every allowed value must match the declared option type."
                )

            self._validate_numeric_value(value)

            if self.minimum is not None:
                raise ValueError(
                    "An allowed value is below the minimum constraint."
                )

            if self.maximum is not None:
                raise ValueError(
                    "An allowed value exceeds the maximum constraint."
                )

    def _validate_numeric_value(self, value: object) -> None:
        """Validate numeric constraints without accepting booleans."""

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return

        if self.minimum is not None and value < self.minimum:
            raise ValueError(
                "An allowed value is below the minimum constraint."
            )

        if self.maximum is not None and value > self.maximum:
            raise ValueError(
                "An allowed value exceeds the maximum constraint."
            )

    def _validate_numeric_bounds(self) -> None:
        """Validate minimum and maximum constraints."""

        numeric_types = (int, float)

        if self.minimum is not None:
            if type(self.minimum) not in numeric_types:
                raise TypeError("'minimum' must be an integer, float or None.")

        if self.maximum is not None:
            if type(self.maximum) not in numeric_types:
                raise TypeError("'maximum' must be an integer, float or None.")

        if self.option_type not in (int, float):
            if self.minimum is not None or self.maximum is not None:
                raise ValueError(
                    "Numeric bounds can only be used with int or float options."
                )

        if (
            self.minimum is not None
            and self.maximum is not None
            and self.minimum > self.maximum
        ):
            raise ValueError("'minimum' cannot exceed 'maximum'.")

    def _validate_default(self) -> None:
        """Validate the default value against the declared constraints."""

        if self.default is MISSING:
            return

        if type(self.default) is not self.option_type:
            raise TypeError(
                "The default value must match the declared option type."
            )

        if (
            self.allowed_values is not None
            and self.default not in self.allowed_values
        ):
            raise ValueError(
                "The default value must belong to 'allowed_values'."
            )

        self._validate_numeric_value(self.default)
