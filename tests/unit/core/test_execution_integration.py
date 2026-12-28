"""Integration tests for execution context and lifecycle."""

from gaia.core.context import ExecutionContext
from gaia.core.engine import ExecutionEngine
from gaia.core.models.metadata import ModuleMetadata
from gaia.core.models.options import ModuleOption
from gaia.core.models.results import ModuleResult, ValidationResult
from gaia.core.modules.base import BaseModule
from gaia.core.pipeline import Pipeline


class TextEcho(BaseModule):
    cleaned = False

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="test.text.echo",
            name="Text Echo",
            version="1.0.0",
            description="Echo text.",
            author="GAIA",
            category="testing",
            api_version="1.0",
        )

    @classmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        return ()

    def validate(self) -> ValidationResult:
        return ValidationResult(valid=True)

    def prepare(self) -> None:
        assert self.execution_context is not None
        self.execution_context.set_resource("prepared", True)

    def run(self) -> ModuleResult:
        assert self.execution_context is not None
        return ModuleResult(
            success=True,
            data=self.execution_context.input_data,
            message="Echo completed.",
        )

    def cleanup(self) -> None:
        type(self).cleaned = True
        if self.execution_context is not None:
            self.execution_context.resources.clear()


class TextPrefix(TextEcho):
    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="test.text.prefix",
            name="Text Prefix",
            version="1.0.0",
            description="Prefix text.",
            author="GAIA",
            category="testing",
            api_version="1.0",
        )

    @classmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        return (
            ModuleOption(
                name="prefix",
                description="Prefix text.",
                option_type=str,
                required=False,
                default=">",
            ),
        )

    def run(self) -> ModuleResult:
        assert self.execution_context is not None
        data = self.execution_context.input_data
        return ModuleResult(
            success=True,
            data=f"{self.config['prefix']}{data}",
            message="Prefix applied.",
        )


def test_sequential_pipeline_handoff_and_cleanup() -> None:
    TextEcho.cleaned = False
    echo = TextEcho({})
    prefix = TextPrefix({"prefix": "X"})

    outcome = ExecutionEngine().execute(
        Pipeline((echo, prefix)),
        ExecutionContext(input_data="hello"),
    )

    assert outcome.success
    assert outcome.final_data == "Xhello"
    assert TextEcho.cleaned
    assert len(outcome.results) == 2


def test_invalid_configuration_prevents_preparation() -> None:
    prefix = TextPrefix({"prefix": 123})

    outcome = ExecutionEngine().execute(Pipeline((prefix,)))

    assert not outcome.success
    assert outcome.results[0].stage == "configuration"
