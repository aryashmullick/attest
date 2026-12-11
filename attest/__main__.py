import argparse
import sys

from attest.registry import REGISTRY, run_all
from attest.report import format_json, format_table
from attest.scorecard import build, load_controls
from attest.snapshot import load_snapshot


def main(argv=None):
    parser = argparse.ArgumentParser(prog="attest", description="Score a Linux snapshot against security checks.")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="run every check on a snapshot file")
    scan.add_argument("snapshot", help="path to a snapshot JSON (e.g. samples/weak.json)")
    scan.add_argument("--json", action="store_true", help="print machine-readable JSON instead of a table")
    args = parser.parse_args(argv)

    try:
        snapshot = load_snapshot(args.snapshot)
    except (OSError, ValueError) as e:  # missing file, or not valid JSON
        print(f"attest: can't read {args.snapshot}: {e}", file=sys.stderr)
        return 2

    results = run_all(snapshot)
    card = build(results)
    fmt = format_json if args.json else format_table
    print(fmt(REGISTRY, results, args.snapshot, card, load_controls()))
    return 1 if any(r["status"] != "pass" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
