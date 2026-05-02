import argparse
import json
import sys
from pathlib import Path

from .extractor import extract_connections, extract_messages
from .runner import DEFAULT_MODEL


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="leads",
        description="Extract structured JSON from LinkedIn page text using a local LLM.",
    )
    parser.add_argument(
        "--type", required=True, choices=["connections", "messages"],
        help="Page type to extract.",
    )
    parser.add_argument(
        "--input", required=True, type=Path, help="Path to a UTF-8 text file.",
    )
    parser.add_argument(
        "--out", type=Path, default=None,
        help="Output JSON file path. Defaults to stdout.",
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL,
        help=f"Ollama model tag (default: {DEFAULT_MODEL}).",
    )
    args = parser.parse_args(argv)

    text = args.input.read_text(encoding="utf-8")

    if args.type == "connections":
        result = extract_connections(text, model=args.model)
    else:
        result = extract_messages(text, model=args.model)

    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        sys.stdout.write(rendered + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
