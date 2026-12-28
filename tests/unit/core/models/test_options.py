"""Unit tests for GAIA module configuration options"""

from dataclasses import FrozenInstanceError

import pytest

from gaia.core.models.options import MISSING, ModuleOption


@pytest.fixture
def valid_option() -> ModuleOption:
    """Provide a valid module option."""

    return ModuleOption(
        name="port",
        description="Network port to analyze.",
        option_type=int,
        required=True,
        default=8080,
        minimum=1,
        maximum=65535,
    )


def test_option_creation(valid_option: ModuleOption) -> None:
    """A valid option should be created successfully."""

    assert valid_option.name == "port"
    assert valid_option.description == "Network port to analyze."
    assert valid_option.option_type is int
    assert valid_option.required is True
    assert valid_option.default == 8080
    assert valid_option.minimum == 1
    assert valid_option.maximum == 65535


def test_option_is_immutable(valid_option: ModuleOption) -> None:
    """Option definitions must not be modified after initialization."""

    with pytest.raises(FrozenInstanceError):
        valid_option.name = "modified"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("name", "   "),
        ("name", "\t"),
        ("description", ""),
        ("description", "   "),
        ("description", "\n"),
    ],
)
def test_option_rejects_empty_text_fields(
    field: str,
    value: str,
) -> None:
    """Text fields must not be empty or whitespace-only."""

    values = {
        "name": "port",
        "description": "Network port.",
        "option_type": int,
    }

    values[field] = value

    with pytest.raises(ValueError):
        ModuleOption(**values)


@pytest.mark.parametrize("option_type", [str, int, float, bool])
def test_option_accepts_supported_types(option_type: type) -> None:
    """All supported Python types should be accepted."""

    option = ModuleOption(
        name="test",
        description="Test option.",
        option_type=option_type,
    )

    assert option.option_type is option_type


@pytest.mark.parametrize(
    "option_type",
    [list, dict, tuple, set, object, None],
)
def test_option_rejects_unsupported_types(option_type: type) -> None:
    """Unsupported option types must be rejected."""

    with pytest.raises(TypeError):
        ModuleOption(
            name="test",
            description="Test option.",
            option_type=option_type,
        )


@pytest.mark.parametrize("required", [None, 1, 0, "yes", []])
def test_option_rejects_invalid_required_values(
    required: object,
) -> None:
    """The required field must be a boolean."""

    with pytest.raises(TypeError):
        ModuleOption(
            name="test",
            description="Test option.",
            option_type=str,
            required=required,
        )


def test_option_accepts_missing_default() -> None:
    """MISSING should represent an undefined default value."""

    option = ModuleOption(
        name="interface",
        description="Network interface.",
        option_type=str,
    )

    assert option.default is MISSING


@pytest.mark.parametrize(
    ("option_type", "default"),
    [
        (str, "eth0"),
        (int, 8080),
        (float, 0.95),
        (bool, True),
    ],
)
def test_option_accepts_valid_defaults(
    option_type: type,
    default: object,
) -> None:
    """Defaults must match the declared option type."""

    option = ModuleOption(
        name="test",
        description="Test option.",
        option_type=option_type,
        default=default,
    )

    assert option.default == default


@pytest.mark.parametrize(
    ("option_type", "default"),
    [
        (str, 123),
        (int, True),
        (int, 1.5),
        (float, 1),
        (bool, 0),
        (bool, "True"),
    ],
)
def test_option_rejects_invalid_defaults(
    option_type: type,
    default: object,
) -> None:
    """Defaults with incompatible types must be rejected."""

    with pytest.raises(TypeError):
        ModuleOption(
            name="test",
            description="Test option.",
            option_type=option_type,
            default=default,
        )


def test_option_accepts_allowed_values() -> None:
    """A valid collection of allowed values should be accepted."""

    option = ModuleOption(
        name="protocol",
        description="Network protocol.",
        option_type=str,
        allowed_values=("tcp", "udp", "icmp"),
    )

    assert option.allowed_values == ("tcp", "udp", "icmp")


def test_option_rejects_empty_allowed_values() -> None:
    """An empty allowed_values tuple must be rejected."""

    with pytest.raises(ValueError):
        ModuleOption(
            name="protocol",
            description="Network protocol.",
            option_type=str,
            allowed_values=(),
        )


@pytest.mark.parametrize(
    "allowed_values",
    [
        ["tcp", "udp"],
        {"tcp", "udp"},
        "tcp",
        123,
    ],
)
def test_option_rejects_invalid_allowed_values(
    allowed_values: object,
) -> None:
    """allowed_values must be a tuple or None."""

    with pytest.raises(TypeError):
        ModuleOption(
            name="protocol",
            description="Network protocol.",
            option_type=str,
            allowed_values=allowed_values,
        )


def test_option_rejects_incompatible_allowed_values() -> None:
    """Allowed values must match the declared option type."""

    with pytest.raises(TypeError):
        ModuleOption(
            name="port",
            description="Network port.",
            option_type=int,
            allowed_values=(80, "443"),
        )


def test_option_rejects_default_outside_allowed_values() -> None:
    """The default must belong to the allowed values."""

    with pytest.raises(ValueError):
        ModuleOption(
            name="protocol",
            description="Network protocol.",
            option_type=str,
            default="ftp",
            allowed_values=("tcp", "udp"),
        )


@pytest.mark.parametrize(
    ("minimum", "maximum"),
    [
        (1, 65535),
        (0.0, 1.0),
        (10, 10),
    ],
)
def test_option_accepts_valid_numeric_bounds(
    minimum: int | float,
    maximum: int | float,
) -> None:
    """Valid numeric bounds should be accepted."""

    option = ModuleOption(
        name="threshold",
        description="Numeric threshold.",
        option_type=float,
        minimum=minimum,
        maximum=maximum,
    )

    assert option.minimum == minimum
    assert option.maximum == maximum


def test_option_rejects_minimum_greater_than_maximum() -> None:
    """The minimum must not exceed the maximum."""

    with pytest.raises(ValueError):
        ModuleOption(
            name="threshold",
            description="Numeric threshold.",
            option_type=int,
            minimum=100,
            maximum=10,
        )


@pytest.mark.parametrize(
    ("minimum", "maximum"),
    [
        ("1", 10),
        (1, "10"),
        (True, 10),
        (1, False),
    ],
)
def test_option_rejects_invalid_numeric_bounds(
    minimum: object,
    maximum: object,
) -> None:
    """Numeric bounds must be integers or floats, excluding booleans."""

    with pytest.raises(TypeError):
        ModuleOption(
            name="threshold",
            description="Numeric threshold.",
            option_type=int,
            minimum=minimum,
            maximum=maximum,
        )


@pytest.mark.parametrize("option_type", [str, bool])
def test_option_rejects_numeric_bounds_for_non_numeric_types(
    option_type: type,
) -> None:
    """Numeric bounds cannot be used with strings or booleans."""

    with pytest.raises(ValueError):
        ModuleOption(
            name="test",
            description="Test option.",
            option_type=option_type,
            minimum=1,
        )


@pytest.mark.parametrize(
    ("default", "minimum", "maximum"),
    [
        (0, 1, 100),
        (101, 1, 100),
    ],
)
def test_option_rejects_default_outside_numeric_bounds(
    default: int,
    minimum: int,
    maximum: int,
) -> None:
    """The default must respect numeric constraints."""

    with pytest.raises(ValueError):
        ModuleOption(
            name="threshold",
            description="Numeric threshold.",
            option_type=int,
            default=default,
            minimum=minimum,
            maximum=maximum,
        )


def test_option_accepts_default_inside_numeric_bounds() -> None:
    """A default within numeric bounds should be accepted."""

    option = ModuleOption(
        name="threshold",
        description="Numeric threshold.",
        option_type=float,
        default=0.85,
        minimum=0.0,
        maximum=1.0,
    )

    assert option.default == 0.85


def test_option_preserves_configuration() -> None:
    """Option values must remain unchanged after initialization."""

    option = ModuleOption(
        name="interface",
        description="Network interface.",
        option_type=str,
        required=False,
        default="eth0",
        allowed_values=("eth0", "wlan0"),
    )

    assert option.name == "interface"
    assert option.default == "eth0"
    assert option.allowed_values == ("eth0", "wlan0")


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_option_rejects_non_finite_numeric_defaults(value: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        ModuleOption(
            name="threshold",
            description="Numeric threshold.",
            option_type=float,
            default=value,
        )


@pytest.mark.parametrize("bound", [float("nan"), float("inf"), float("-inf")])
def test_option_rejects_non_finite_numeric_bounds(bound: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        ModuleOption(
            name="threshold",
            description="Numeric threshold.",
            option_type=float,
            minimum=bound,
        )
