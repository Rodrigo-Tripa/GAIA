"""Generic module configuration validation."""

from collections.abc import Mapping
from math import isfinite

from gaia.core.models.options import MISSING, ModuleOption
from gaia.core.models.results import ValidationResult


def validate_configuration(
    options: tuple[ModuleOption, ...],
    config: Mapping[str, object],
) -> tuple[Mapping[str, object], ValidationResult]:
    """Apply defaults and validate generic option constraints."""

    if not isinstance(config, Mapping):
        raise TypeError("'config' must be a mapping.")

    values: dict[str, object] = dict(config)
    errors: list[str] = []
    names: set[str] = set()

    for option in options:
        if not isinstance(option, ModuleOption):
            raise TypeError("Every declared option must be a ModuleOption.")
        if option.name in names:
            errors.append(f"Duplicate option definition: '{option.name}'.")
        names.add(option.name)

        if option.name not in values:
            if option.default is not MISSING:
                values[option.name] = option.default
            elif option.required:
                errors.append(f"Required option '{option.name}' is missing.")
            continue

        value = values[option.name]
        if type(value) is not option.option_type:
            errors.append(
                f"Option '{option.name}' must be of type "
                f"{option.option_type.__name__}, got {type(value).__name__}."
            )
            continue

        if option.allowed_values is not None and value not in option.allowed_values:
            errors.append(f"Option '{option.name}' is not one of the allowed values.")

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if not isfinite(value):
                errors.append(f"Option '{option.name}' must be finite.")
                continue
            if option.minimum is not None and value < option.minimum:
                errors.append(f"Option '{option.name}' is below its minimum.")
            if option.maximum is not None and value > option.maximum:
                errors.append(f"Option '{option.name}' exceeds its maximum.")

    for name in values:
        if name not in names:
            errors.append(f"Unknown configuration option '{name}'.")

    result = ValidationResult(valid=not errors, errors=tuple(errors))
    return values, result
