import argparse
import sys
from pathlib import Path
from typing import List, Optional

from lark.exceptions import LarkError

from src.parser_engine import ConfigEngine, ConfigError
from src.toml_writer import dumps

GRAMMAR_PATH = (
    Path(__file__).resolve().parent / "grammar.lark"
)


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Translate config language to TOML"
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="Path to input config file",
    )
    return parser


def run(input_path: str) -> int:
    """Read file, translate and print TOML to stdout."""
    try:
        source = Path(input_path).read_text(
            encoding="utf-8"
        )
        engine = ConfigEngine(str(GRAMMAR_PATH))
        tree = engine.parse(source)
        data = engine.evaluate(tree)
        print(dumps(data), end="")
        return 0
    except (LarkError, ConfigError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return run(args.input)


if __name__ == "__main__":
    sys.exit(main())