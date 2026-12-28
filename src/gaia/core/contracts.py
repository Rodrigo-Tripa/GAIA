"""Stable, lightweight input and output contracts for GAIA modules."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DataContract:
    """Describe module data using a stable type identifier."""

    type_id: str
    description: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.type_id, str) or not self.type_id.strip():
            raise ValueError("'type_id' must be a non-empty string.")
        if not isinstance(self.description, str):
            raise TypeError("'description' must be a string.")


ANY = DataContract("*", "Any structured value.")
BYTES = DataContract("bytes", "Raw byte data.")
TEXT = DataContract("text", "Text data.")
JSON = DataContract("json", "JSON-compatible structured data.")
FEATURES = DataContract("features", "Extracted feature data.")
SCORES = DataContract("scores", "Anomaly or classification scores.")
RESULTS = DataContract("results", "Structured analysis results.")


def compatible(output: DataContract, input_contract: DataContract) -> bool:
    """Return whether a contract can be handed to an input contract."""
    if not isinstance(output, DataContract) or not isinstance(
        input_contract,
        DataContract,
    ):
        raise TypeError("Compatibility requires two DataContract instances.")
    return (
        output.type_id == "*"
        or input_contract.type_id == "*"
        or (output.type_id == input_contract.type_id)
    )
