"""Representation and validation of sequential GAIA pipelines."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from gaia.core.modules.base import BaseModule


@dataclass(frozen=True, slots=True)
class PipelineComponent:
    """An explicitly selected module instance."""

    module: BaseModule


class Pipeline:
    """Ordered collection of module instances for sequential execution."""

    def __init__(
        self,
        components: Iterable[BaseModule | PipelineComponent] = (),
    ) -> None:
        self._components: tuple[PipelineComponent, ...] = tuple(
            component
            if isinstance(component, PipelineComponent)
            else PipelineComponent(component)
            for component in components
        )

        seen: set[int] = set()
        for component in self._components:
            module = component.module
            if not isinstance(module, BaseModule):
                raise TypeError(
                    "Every pipeline component must be a BaseModule instance."
                )
            identity = id(module)
            if identity in seen:
                raise ValueError(
                    "A module instance may appear only once in a pipeline."
                )
            seen.add(identity)

    @property
    def components(self) -> tuple[PipelineComponent, ...]:
        return self._components

    def __iter__(self) -> Iterator[PipelineComponent]:
        return iter(self._components)

    def __len__(self) -> int:
        return len(self._components)
