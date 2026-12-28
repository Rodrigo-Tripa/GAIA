"""Sequential execution orchestration for GAIA modules."""

from gaia.core.config import validate_configuration
from gaia.core.context import ExecutionContext
from gaia.core.contracts import compatible
from gaia.core.exceptions import (
    ConcurrentExecutionError,
    ConfigurationError,
    ExecutionError,
    PipelineValidationError,
    PreparationError,
)
from gaia.core.models.results import (
    ExecutionOutcome,
    ModuleExecutionResult,
    ModuleResult,
)
from gaia.core.modules.base import BaseModule
from gaia.core.pipeline import Pipeline


class ExecutionEngine:
    """Validate and execute explicitly assembled sequential pipelines."""

    def execute(
        self,
        pipeline: Pipeline,
        context: ExecutionContext | None = None,
    ) -> ExecutionOutcome:
        if not isinstance(pipeline, Pipeline):
            raise TypeError("'pipeline' must be a Pipeline.")

        execution_context = context or ExecutionContext()
        modules = [component.module for component in pipeline.components]
        results: list[ModuleExecutionResult] = []
        prepared: list[BaseModule] = []
        cleanup_errors: list[Exception] = []
        outcome: ExecutionOutcome | None = None
        error: Exception

        if not modules:
            return ExecutionOutcome(
                success=False,
                execution_id=execution_context.execution_id,
                error=PipelineValidationError("The pipeline is empty."),
            )

        acquired: list[BaseModule] = []
        for module in modules:
            if not module._try_acquire_execution():
                for acquired_module in acquired:
                    acquired_module._release_execution()
                raise ConcurrentExecutionError(
                    f"Module '{type(module).__name__}' is already executing."
                )
            acquired.append(module)

        try:
            try:
                compatibility_error = self._validate_pipeline(modules)
            except Exception as exc:
                error = PipelineValidationError(
                    "Pipeline contract validation raised an unexpected exception."
                )
                error.__cause__ = exc
                outcome = ExecutionOutcome(
                    success=False,
                    execution_id=execution_context.execution_id,
                    error=error,
                )
            else:
                if compatibility_error is not None:
                    outcome = ExecutionOutcome(
                        success=False,
                        execution_id=execution_context.execution_id,
                        error=compatibility_error,
                    )

            if outcome is None:
                for module in modules:
                    try:
                        module_id = module.get_metadata().id
                        options = module.get_options()
                    except Exception as exc:
                        error = ConfigurationError(
                            "Module metadata or options could not be inspected."
                        )
                        error.__cause__ = exc
                        results.append(
                            ModuleExecutionResult(
                                module_id=(
                                    getattr(module, "__class__", object).__name__
                                ),
                                success=False,
                                stage="configuration",
                                message=str(error),
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break

                    try:
                        normalized, config_result = validate_configuration(
                            options,
                            module.config,
                        )
                    except Exception as exc:
                        error = ConfigurationError(
                            f"Configuration validation raised an exception "
                            f"for '{module_id}'."
                        )
                        error.__cause__ = exc
                        results.append(
                            ModuleExecutionResult(
                                module_id=module_id,
                                success=False,
                                stage="configuration",
                                message=str(error),
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break

                    if not config_result.valid:
                        error = ConfigurationError(
                            f"Configuration validation failed for '{module_id}'. "
                            + " ".join(config_result.errors)
                        )
                        results.append(
                            ModuleExecutionResult(
                                module_id=module_id,
                                success=False,
                                stage="configuration",
                                message="Configuration validation failed.",
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break

                    module._set_normalized_config(normalized)
                    try:
                        validation = module.validate()
                    except Exception as exc:
                        error = ConfigurationError(
                            f"Module validation raised an exception for '{module_id}'."
                        )
                        error.__cause__ = exc
                        results.append(
                            ModuleExecutionResult(
                                module_id=module_id,
                                success=False,
                                stage="validation",
                                message=str(error),
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break

                    if not validation.valid:
                        error = ConfigurationError(
                            f"Module validation failed for '{module_id}'. "
                            + " ".join(validation.errors)
                        )
                        results.append(
                            ModuleExecutionResult(
                                module_id=module_id,
                                success=False,
                                stage="validation",
                                message="Module validation failed.",
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break

            if outcome is None:
                for module in modules:
                    prepared.append(module)
                    module._set_execution_context(execution_context)
                    try:
                        module_id = module.get_metadata().id
                    except Exception as exc:
                        error = ConfigurationError(
                            "Module metadata could not be inspected before preparation."
                        )
                        error.__cause__ = exc
                        results.append(
                            ModuleExecutionResult(
                                module_id=type(module).__name__,
                                success=False,
                                stage="preparation",
                                message=str(error),
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break
                    try:
                        module.prepare()
                    except Exception as exc:
                        error = PreparationError(
                            f"Preparation failed for module '{module_id}'."
                        )
                        error.__cause__ = exc
                        results.append(
                            ModuleExecutionResult(
                                module_id=module_id,
                                success=False,
                                stage="preparation",
                                message=str(error),
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break

            if outcome is None:
                for module in modules:
                    try:
                        module_id = module.get_metadata().id
                    except Exception as exc:
                        error = ConfigurationError(
                            "Module metadata could not be inspected for execution."
                        )
                        error.__cause__ = exc
                        results.append(
                            ModuleExecutionResult(
                                module_id=type(module).__name__,
                                success=False,
                                stage="execution",
                                message=str(error),
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break
                    try:
                        module_result = module.run()
                        if not isinstance(module_result, ModuleResult):
                            raise TypeError(
                                f"Module '{module_id}.run()' must return "
                                "a ModuleResult."
                            )
                    except Exception as exc:
                        error = ExecutionError(
                            f"Execution raised an exception for module '{module_id}'."
                        )
                        error.__cause__ = exc
                        results.append(
                            ModuleExecutionResult(
                                module_id=module_id,
                                success=False,
                                stage="execution",
                                message=str(error),
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=execution_context.input_data,
                            error=error,
                        )
                        break

                    if not module_result.success:
                        error = ExecutionError(
                            f"Module '{module_id}' returned success=False."
                        )
                        results.append(
                            ModuleExecutionResult(
                                module_id=module_id,
                                success=False,
                                stage="execution",
                                data=module_result.data,
                                message=module_result.message,
                                metadata=module_result.metadata,
                                error=error,
                            )
                        )
                        outcome = ExecutionOutcome(
                            success=False,
                            execution_id=execution_context.execution_id,
                            results=tuple(results),
                            final_data=module_result.data,
                            error=error,
                        )
                        break

                    execution_context.set_input(module_result.data)
                    results.append(
                        ModuleExecutionResult(
                            module_id=module_id,
                            success=True,
                            stage="execution",
                            data=module_result.data,
                            message=module_result.message,
                            metadata=module_result.metadata,
                        )
                    )

                if outcome is None:
                    outcome = ExecutionOutcome(
                        success=True,
                        execution_id=execution_context.execution_id,
                        results=tuple(results),
                        final_data=execution_context.input_data,
                    )
        except Exception as exc:
            error = ExecutionError(
                "Execution encountered an unexpected lifecycle exception."
            )
            error.__cause__ = exc
            outcome = ExecutionOutcome(
                success=False,
                execution_id=execution_context.execution_id,
                results=tuple(results),
                final_data=execution_context.input_data,
                error=error,
            )
        finally:
            for module in reversed(prepared):
                try:
                    module.cleanup()
                except Exception as exc:
                    cleanup_errors.append(exc)

            cleanup_errors.extend(execution_context.resources.clear())

            for module in modules:
                module._set_execution_context(None)

            for module in acquired:
                module._release_execution()

        if outcome is None:
            outcome = ExecutionOutcome(
                success=False,
                execution_id=execution_context.execution_id,
                results=tuple(results),
                final_data=execution_context.input_data,
                error=ExecutionError("Execution terminated without a result."),
            )

        if cleanup_errors:
            if outcome.success:
                cleanup_error = ExecutionError(
                    "One or more modules or resources failed during cleanup."
                )
                return ExecutionOutcome(
                    success=False,
                    execution_id=outcome.execution_id,
                    results=outcome.results,
                    final_data=outcome.final_data,
                    error=cleanup_error,
                    cleanup_errors=tuple(cleanup_errors),
                )
            return ExecutionOutcome(
                success=False,
                execution_id=outcome.execution_id,
                results=outcome.results,
                final_data=outcome.final_data,
                error=outcome.error,
                cleanup_errors=tuple(cleanup_errors),
            )

        return outcome

    def _validate_pipeline(
        self,
        modules: list[BaseModule],
    ) -> PipelineValidationError | None:
        for index, module in enumerate(modules):
            if index == 0:
                continue
            previous = modules[index - 1]
            try:
                output_contract = previous.get_output_contract()
                input_contract = module.get_input_contract()
            except Exception as exc:
                error = PipelineValidationError(
                    "Unexpected contract inspection failure."
                )
                error.__cause__ = exc
                return error
            if not compatible(output_contract, input_contract):
                try:
                    output_id = output_contract.type_id
                    input_id = input_contract.type_id
                    module_id = module.get_metadata().id
                except Exception as exc:
                    error = PipelineValidationError(
                        "Unable to identify an incompatible pipeline contract."
                    )
                    error.__cause__ = exc
                    return error
                return PipelineValidationError(
                    f"Output contract '{output_id}' is incompatible with "
                    f"input contract '{input_id}' for module '{module_id}'."
                )
        return None
