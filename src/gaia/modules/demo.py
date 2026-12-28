"""Minimal demonstration modules that validate Core infrastructure."""

from gaia.core.contracts import TEXT, DataContract
from gaia.core.models.metadata import ModuleMetadata
from gaia.core.models.options import ModuleOption
from gaia.core.models.results import ModuleResult, ValidationResult
from gaia.core.modules.base import BaseModule


class EchoModule(BaseModule):
    """Return the input data unchanged."""

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="demo.echo",
            name="Echo",
            version="1.0.0",
            description="Return input data unchanged.",
            author="GAIA",
            category="demonstration",
            api_version="1.0",
        )

    @classmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        return ()

    @classmethod
    def get_input_contract(cls) -> DataContract:
        return TEXT

    @classmethod
    def get_output_contract(cls) -> DataContract:
        return TEXT

    def validate(self) -> ValidationResult:
        return ValidationResult(valid=True)

    def prepare(self) -> None:
        if self.execution_context is not None:
            self.execution_context.set_resource("echo.ready", True)

    def run(self) -> ModuleResult:
        data = (
            self.execution_context.input_data
            if self.execution_context is not None
            else None
        )
        return ModuleResult(
            success=True,
            data=data,
            message="Echo completed.",
            metadata={"received": data},
        )

    def cleanup(self) -> None:
        if self.execution_context is not None:
            self.execution_context.resources.remove("echo.ready")


class PrefixModule(BaseModule):
    """Prefix text data with a configured string."""

    @classmethod
    def get_metadata(cls) -> ModuleMetadata:
        return ModuleMetadata(
            id="demo.prefix",
            name="Text Prefix",
            version="1.0.0",
            description="Prefix input text with a configured value.",
            author="GAIA",
            category="demonstration",
            api_version="1.0",
        )

    @classmethod
    def get_options(cls) -> tuple[ModuleOption, ...]:
        return (
            ModuleOption(
                name="prefix",
                description="Text added before the input.",
                option_type=str,
                required=False,
                default="GAIA:",
            ),
        )

    @classmethod
    def get_input_contract(cls) -> DataContract:
        return TEXT

    @classmethod
    def get_output_contract(cls) -> DataContract:
        return TEXT

    def validate(self) -> ValidationResult:
        value = self.config.get("prefix")
        if not isinstance(value, str):
            return ValidationResult(
                valid=False,
                errors=("Option 'prefix' must be text.",),
            )
        return ValidationResult(valid=True)

    def prepare(self) -> None:
        pass

    def run(self) -> ModuleResult:
        prefix = str(self.config["prefix"])
        data = (
            self.execution_context.input_data
            if self.execution_context is not None
            else ""
        )
        return ModuleResult(
            success=True,
            data=f"{prefix}{data}",
            message="Prefix applied.",
        )

    def cleanup(self) -> None:
        pass
