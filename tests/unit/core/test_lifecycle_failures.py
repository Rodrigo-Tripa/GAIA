"""Lifecycle failure and cleanup tests."""

from gaia.core.engine import ExecutionEngine
from gaia.core.models.metadata import ModuleMetadata
from gaia.core.models.options import ModuleOption
from gaia.core.models.results import ModuleResult, ValidationResult
from gaia.core.modules.base import BaseModule
from gaia.core.pipeline import Pipeline


class FailureModule(BaseModule):
    cleanup_calls = 0
    prepare_error: Exception | None = None
    cleanup_error: Exception | None = None

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="test.failure",
            name="Failure",
            version="1.0.0",
            description="Failure test.",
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
        if type(self).prepare_error is not None:
            raise type(self).prepare_error

    def run(self) -> ModuleResult:
        raise RuntimeError("original")

    def cleanup(self) -> None:
        type(self).cleanup_calls += 1
        if type(self).cleanup_error is not None:
            raise type(self).cleanup_error


def setup_function() -> None:
    FailureModule.cleanup_calls = 0
    FailureModule.prepare_error = None
    FailureModule.cleanup_error = None


def test_cleanup_runs_after_execution_error() -> None:
    module = FailureModule({})

    outcome = ExecutionEngine().execute(Pipeline((module,)))

    assert not outcome.success
    assert FailureModule.cleanup_calls == 1
    assert isinstance(outcome.error.__cause__, RuntimeError)


def test_original_error_is_preserved_when_cleanup_also_fails() -> None:
    FailureModule.cleanup_error = RuntimeError("cleanup")
    module = FailureModule({})

    outcome = ExecutionEngine().execute(Pipeline((module,)))

    assert not outcome.success
    assert isinstance(outcome.error.__cause__, RuntimeError)
    assert outcome.error.__cause__.args == ("original",)
    assert len(outcome.cleanup_errors) == 1
