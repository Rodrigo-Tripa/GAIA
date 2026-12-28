"""Execution context and controlled resources."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from uuid import uuid4


@dataclass
class ExecutionResources:
    """A module-owned resource namespace with explicit close support."""

    _values: dict[str, object] = field(default_factory=dict)
    _order: list[str] = field(default_factory=list)
    _close_errors: list[Exception] = field(default_factory=list)

    def set(self, name: str, value: object) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("'name' must be a non-empty string.")
        if name in self._values:
            self._order.remove(name)
            previous = self._values.pop(name)
            try:
                close = getattr(previous, "close", None)
                if callable(close):
                    close()
                else:
                    exit_method = getattr(previous, "__exit__", None)
                    if callable(exit_method):
                        exit_method(None, None, None)
            except Exception as exc:
                self._close_errors.append(exc)
        self._values[name] = value
        self._order.append(name)

    def get(self, name: str, default: object = None) -> object:
        return self._values.get(name, default)

    def remove(self, name: str) -> object:
        value = self._values.pop(name, None)
        if name in self._order:
            self._order.remove(name)
        return value

    def clear(self) -> tuple[Exception, ...]:
        """Close all remaining resources in reverse acquisition order once."""
        errors: list[Exception] = []
        errors.extend(self._close_errors)
        self._close_errors.clear()
        while self._order:
            name = self._order.pop()
            value = self._values.pop(name, None)
            if value is None:
                continue
            try:
                close = getattr(value, "close", None)
                if callable(close):
                    close()
                    continue
                exit_method = getattr(value, "__exit__", None)
                if callable(exit_method):
                    exit_method(None, None, None)
            except Exception as exc:
                errors.append(exc)
        self._values.clear()
        return tuple(errors)


@dataclass(slots=True)
class ExecutionContext:
    """Per-execution information supplied to modules."""

    input_data: object = None
    metadata: Mapping[str, object] = field(default_factory=dict)
    execution_id: str = field(default_factory=lambda: str(uuid4()))
    communication: dict[str, object] = field(default_factory=dict)
    resources: ExecutionResources = field(default_factory=ExecutionResources)
    input_source: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.execution_id, str) or not self.execution_id:
            raise ValueError("'execution_id' must be a non-empty string.")
        if not isinstance(self.metadata, Mapping):
            raise TypeError("'metadata' must be a mapping.")
        normalized = dict(self.metadata)
        if not all(isinstance(key, str) for key in normalized):
            raise TypeError("Every metadata key must be a string.")
        object.__setattr__(self, "metadata", MappingProxyType(normalized))
        if self.input_source is not None and not isinstance(self.input_source, str):
            raise TypeError("'input_source' must be a string or None.")

    def set_input(self, data: object) -> None:
        """Replace input data with the output of the preceding component."""
        self.input_data = data

    def set_resource(self, name: str, value: object) -> None:
        self.resources.set(name, value)

    def get_resource(self, name: str, default: object = None) -> object:
        return self.resources.get(name, default)
