"""Regression tests for Core stabilization fixes."""

import threading
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from gaia.cli import main
from gaia.core.context import ExecutionResources
from gaia.core.engine import ExecutionEngine
from gaia.core.exceptions import ConcurrentExecutionError
from gaia.core.models.metadata import ModuleMetadata
from gaia.core.models.options import ModuleOption
from gaia.core.models.results import (
    ExecutionOutcome,
    ModuleExecutionResult,
    ModuleResult,
    ValidationResult,
)
from gaia.core.modules.base import BaseModule
from gaia.core.pipeline import Pipeline


class CloseResource:
    def __init__(self, name: str, calls: list[str]) -> None:
        self.name = name
        self.calls = calls

    def close(self) -> None:
        self.calls.append(self.name)


class FailingClose:
    def close(self) -> None:
        raise RuntimeError("close failed")


class DefaultModule(BaseModule):
    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            "test.default",
            "Default",
            "1.0",
            "Default test",
            "GAIA",
            "testing",
            "1.0",
        )

    @classmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        return (
            ModuleOption(
                "prefix",
                "Prefix",
                str,
                required=False,
                default="GAIA:",
            ),
        )

    def validate(self) -> ValidationResult:
        return ValidationResult(valid=True)

    def prepare(self) -> None:
        pass

    def run(self) -> ModuleResult:
        return ModuleResult(success=True, data=self.config["prefix"])

    def cleanup(self) -> None:
        pass


def test_normalized_default_is_applied_without_mutating_input() -> None:
    original: dict[str, object] = {}
    module = DefaultModule(original)

    outcome = ExecutionEngine().execute(Pipeline((module,)))

    assert outcome.success
    assert outcome.final_data == "GAIA:"
    assert original == {}
    assert module.config["prefix"] == "GAIA:"


def test_explicit_configuration_overrides_default() -> None:
    module = DefaultModule({"prefix": "X"})

    outcome = ExecutionEngine().execute(Pipeline((module,)))

    assert outcome.success
    assert outcome.final_data == "X"


def test_resources_close_lifo_and_removed_resource_is_not_closed() -> None:
    calls: list[str] = []
    resources = ExecutionResources()
    removed = CloseResource("removed", calls)
    resources.set("first", CloseResource("first", calls))
    resources.set("second", CloseResource("second", calls))
    resources.set("removed", removed)

    assert resources.remove("removed") is removed
    errors = resources.clear()

    assert not errors
    assert calls == ["second", "first"]
    assert resources.clear() == ()


def test_resource_close_failure_does_not_stop_remaining_resources() -> None:
    calls: list[str] = []
    resources = ExecutionResources()
    resources.set("failure", FailingClose())
    resources.set("success", CloseResource("success", calls))

    errors = resources.clear()

    assert len(errors) == 1
    assert isinstance(errors[0], RuntimeError)
    assert calls == ["success"]


def test_resource_replacement_closes_previous_resource() -> None:
    calls: list[str] = []
    resources = ExecutionResources()
    resources.set("socket", CloseResource("old", calls))

    resources.set("socket", CloseResource("new", calls))
    errors = resources.clear()

    assert not errors
    assert calls == ["old", "new"]


def test_resource_replacement_close_failure_is_reported() -> None:
    resources = ExecutionResources()
    resources.set("socket", FailingClose())

    resources.set("socket", CloseResource("new", []))
    errors = resources.clear()

    assert len(errors) == 1
    assert isinstance(errors[0], RuntimeError)


class BlockingModule(BaseModule):
    started = threading.Event()
    release = threading.Event()

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            "test.blocking",
            "Blocking",
            "1.0",
            "Blocking test",
            "GAIA",
            "testing",
            "1.0",
        )

    @classmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        return ()

    def validate(self) -> ValidationResult:
        return ValidationResult(valid=True)

    def prepare(self) -> None:
        type(self).started.set()
        assert type(self).release.wait(timeout=2)

    def run(self) -> ModuleResult:
        return ModuleResult(success=True)

    def cleanup(self) -> None:
        pass


def test_same_instance_is_rejected_across_engines_by_real_threads() -> None:
    BlockingModule.started.clear()
    BlockingModule.release.clear()
    module = BlockingModule({})
    first_result: list[ExecutionOutcome] = []
    first_thread = threading.Thread(
        target=lambda: first_result.append(
            ExecutionEngine().execute(Pipeline((module,)))
        )
    )
    first_thread.start()
    assert BlockingModule.started.wait(timeout=2)

    with pytest.raises(ConcurrentExecutionError):
        ExecutionEngine().execute(Pipeline((module,)))

    BlockingModule.release.set()
    first_thread.join(timeout=3)
    assert not first_thread.is_alive()
    assert first_result[0].success


def test_different_instances_can_execute_in_parallel() -> None:
    BarrierModule.started = threading.Barrier(2)
    modules = (BarrierModule({}), BarrierModule({}))
    outcomes: list[ExecutionOutcome] = []
    threads = [
        threading.Thread(
            target=lambda item=module: outcomes.append(
                ExecutionEngine().execute(Pipeline((item,)))
            )
        )
        for module in modules
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=3)

    assert all(outcome.success for outcome in outcomes)


class BarrierModule(BlockingModule):
    started: threading.Barrier

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            "test.barrier",
            "Barrier",
            "1.0",
            "Barrier test",
            "GAIA",
            "testing",
            "1.0",
        )

    def prepare(self) -> None:
        type(self).started.wait(timeout=2)


class InvalidResultModule(DefaultModule):
    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            "test.invalid-result",
            "Invalid Result",
            "1.0",
            "Invalid result test",
            "GAIA",
            "testing",
            "1.0",
        )

    def run(self) -> ModuleResult:
        return {"success": True}  # type: ignore[return-value]


def test_run_must_return_module_result() -> None:
    outcome = ExecutionEngine().execute(Pipeline((InvalidResultModule({}),)))

    assert not outcome.success
    assert outcome.results[0].stage == "execution"
    assert isinstance(outcome.results[0].error.__cause__, TypeError)


def test_execution_outcome_is_immutable() -> None:
    outcome = ExecutionOutcome(
        success=True,
        execution_id="test",
        results=(),
    )
    with pytest.raises(FrozenInstanceError):
        outcome.success = False


def test_module_execution_result_metadata_is_isolated() -> None:
    external = {"value": 1}
    result = ModuleExecutionResult(
        module_id="test",
        success=True,
        stage="execution",
        metadata=external,
    )
    external["value"] = 2

    assert result.metadata == {"value": 1}
    with pytest.raises(TypeError):
        result.metadata["value"] = 3


def test_cli_rejects_missing_input_file() -> None:
    with pytest.raises(SystemExit):
        main(["run", "demo.echo", "--input", "missing-input.txt"])


def test_cli_rejects_duplicate_configuration() -> None:
    with pytest.raises(SystemExit):
        main(
            [
                "run",
                "demo.prefix",
                "--set",
                "demo.prefix.prefix=A",
                "--set",
                "demo.prefix.prefix=B",
            ]
        )


def test_cli_accepts_text_input(capsys) -> None:
    assert main(["run", "demo.echo", "--input", "hello"]) == 0
    assert "hello" in capsys.readouterr().out


def test_cli_accepts_file_input(tmp_path: Path, capsys) -> None:
    input_file = tmp_path / "input.txt"
    input_file.write_text("file-content", encoding="utf-8")

    assert main(["run", "demo.echo", "--input", str(input_file)]) == 0
    assert "file-content" in capsys.readouterr().out


def test_cli_rejects_unknown_module() -> None:
    with pytest.raises(SystemExit):
        main(["run", "does.not.exist"])


def test_cli_rejects_unknown_option() -> None:
    with pytest.raises(SystemExit):
        main(
            [
                "run",
                "demo.prefix",
                "--set",
                "demo.prefix.unknown=value",
            ]
        )


def test_cli_rejects_option_outside_pipeline() -> None:
    with pytest.raises(SystemExit):
        main(
            [
                "run",
                "demo.echo",
                "--set",
                "demo.prefix.prefix=value",
            ]
        )
