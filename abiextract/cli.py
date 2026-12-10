"""Command line entry point for the abiextract tool."""

import argparse
import json
import sys

from .abi import AbiError, collect, load_abi

SELECTOR_KINDS = ("function", "error")
TOPIC_KINDS = ("event",)


def build_parser():
    """Return the argument parser used by main()."""
    parser = argparse.ArgumentParser(
        prog="abiextract",
        description="Print function selectors and event topics for an ABI JSON file.",
    )
    parser.add_argument("abi", help="path to the ABI JSON document")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--selectors", action="store_true", help="functions and errors, the default")
    mode.add_argument("--topics", action="store_true", help="events only")
    mode.add_argument("--all", action="store_true", help="selectors and topics")
    parser.add_argument("--json", action="store_true", help="emit a JSON envelope instead of text")
    return parser


def main(argv=None):
    """Run the CLI and return the process exit code."""
    args = build_parser().parse_args(argv)
    want_selectors = args.selectors or args.all or not (args.topics or args.selectors)
    want_topics = args.topics or args.all
    try:
        entries = load_abi(args.abi)
        rows = []
        if want_selectors:
            rows.extend(collect(entries, SELECTOR_KINDS))
        if want_topics:
            rows.extend(collect(entries, TOPIC_KINDS))
    except (OSError, json.JSONDecodeError, AbiError) as exc:
        print("abiextract: {0}".format(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"abi": args.abi, "entries": rows}, indent=2, sort_keys=True))
    else:
        for row in rows:
            print("{0} {1}".format(row["hex"], row["signature"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
