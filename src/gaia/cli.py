"""Command-line interface for GAIA Core."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from gaia import __version__
from gaia.core.context import ExecutionContext
from gaia.core.engine import ExecutionEngine
from gaia.core.models.options import MISSING
from gaia.core.pipeline import Pipeline
from gaia.registry import create_registry


def _parse_value(text: str, option_type: type) -> object:
    if option_type is bool:
        lowered = text.lower()
        if lowered in ("true", "1", "yes", "on"):
            return True
        if lowered in ("false", "0", "no", "off"):
            return False
        raise argparse.ArgumentTypeError(f"Invalid boolean value '{text}'.")
    if option_type is int:
        return int(text)
    if option_type is float:
        return float(text)
    return text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gaia",
        description="GAIA modular analysis framework.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("list", help="List registered modules.")

    inspect_parser = subparsers.add_parser(
        "inspect",
        help="Inspect a module.",
    )
    inspect_parser.add_argument("module_id")

    run_parser = subparsers.add_parser(
        "run",
        help="Run an explicit module pipeline.",
    )
    run_parser.add_argument("module_ids", nargs="+")
    run_parser.add_argument(
        "--input",
        help="Input text or path to a UTF-8 text file.",
    )
    run_parser.add_argument(
        "--set",
        dest="settings",
        action="append",
        default=[],
        metavar="MODULE_ID.OPTION=VALUE",
        help="Configure a module option.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    registry = create_registry()

    if args.command == "list":
        for module_id in registry.list_ids():
            metadata = registry.get_metadata(module_id)
            print(f"{metadata.id}\t{metadata.name}\t{metadata.version}")
        return 0

    if args.command == "inspect":
        try:
            metadata = registry.get_metadata(args.module_id)
            module_class = registry.get(args.module_id)
        except KeyError as exc:
            parser.error(str(exc))
        print(f"ID: {metadata.id}")
        print(f"Name: {metadata.name}")
        print(f"Version: {metadata.version}")
        print(f"Description: {metadata.description}")
        print(f"Author: {metadata.author}")
        print(f"Category: {metadata.category}")
        print(f"API: {metadata.api_version}")
        print("Options:")
        for option in module_class.get_options():
            default = "required" if option.default is MISSING else repr(option.default)
            print(f"  {option.name}: {option.option_type.__name__}, default={default}")
        return 0

    if args.command == "run":
        input_data: object = args.input or ""
        input_source: str | None = None
        if args.input:
            path = Path(args.input)
            looks_like_path = (
                path.is_absolute()
                or "/" in args.input
                or "\\" in args.input
                or path.suffix != ""
            )
            if path.exists():
                if not path.is_file():
                    parser.error(f"Input path is not a file: '{args.input}'.")
                input_source = str(path)
                try:
                    input_data = path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError) as exc:
                    parser.error(f"Could not read input file '{args.input}': {exc}")
            elif looks_like_path:
                parser.error(f"Input file does not exist: '{args.input}'.")

        selected_ids = tuple(args.module_ids)
        configured_keys: set[tuple[str, str]] = set()
        for setting in args.settings:
            lhs, assignment_separator, _text = setting.partition("=")
            if not assignment_separator:
                parser.error(
                    f"Invalid setting '{setting}'; expected MODULE_ID.OPTION=VALUE."
                )
            module_prefix, option_separator, name = lhs.rpartition(".")
            if not option_separator or not module_prefix or not name:
                parser.error(
                    f"Invalid setting '{setting}'; expected MODULE_ID.OPTION=VALUE."
                )
            if module_prefix not in selected_ids:
                if module_prefix not in registry.list_ids():
                    parser.error(f"Unknown module '{module_prefix}' in configuration.")
                parser.error(
                    f"Configuration '{setting}' targets a module outside "
                    "the selected pipeline."
                )
            key = (module_prefix, name)
            if key in configured_keys:
                parser.error(f"Duplicate configuration for '{module_prefix}.{name}'.")
            configured_keys.add(key)

        instances = []
        for module_id in args.module_ids:
            try:
                module_class = registry.get(module_id)
            except KeyError as exc:
                parser.error(str(exc))

            config: dict[str, object] = {}
            prefix = f"{module_id}."
            for setting in args.settings:
                if not setting.startswith(prefix):
                    continue
                name, separator, text = setting[len(prefix) :].partition("=")
                if not separator:
                    parser.error(f"Invalid setting '{setting}'; expected OPTION=VALUE.")
                found_option = next(
                    (
                        candidate
                        for candidate in module_class.get_options()
                        if candidate.name == name
                    ),
                    None,
                )
                if found_option is None:
                    parser.error(f"Unknown option '{name}' for module '{module_id}'.")
                try:
                    config[name] = _parse_value(text, found_option.option_type)
                except (ValueError, argparse.ArgumentTypeError) as exc:
                    parser.error(str(exc))
            instances.append(module_class(config=config))

        try:
            pipeline = Pipeline(instances)
        except (TypeError, ValueError) as exc:
            parser.error(str(exc))

        outcome = ExecutionEngine().execute(
            pipeline,
            ExecutionContext(
                input_data=input_data,
                input_source=input_source,
            ),
        )
        for result in outcome.results:
            print(
                f"{result.module_id}: "
                f"{'success' if result.success else 'failed'} "
                f"- {result.message}"
            )
        if outcome.success:
            print(outcome.final_data)
            return 0

        if outcome.error is not None:
            print(f"Error: {outcome.error}")
        return 1

    parser.print_help()
    return 0
