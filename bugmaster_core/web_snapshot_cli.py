"""Command-line discovery from a caller-supplied local HTML snapshot."""

import argparse
import json
import sys
from pathlib import Path

from .scope_discovery import discover_web_features


def main(argv=None, stdout=None, stderr=None):
    """Read a local HTML file and print same-origin candidate entry points."""
    output = stdout if stdout is not None else sys.stdout
    errors = stderr if stderr is not None else sys.stderr
    parser = argparse.ArgumentParser(
        description="Discover web entry points from a local HTML snapshot without network access."
    )
    parser.add_argument("snapshot", type=Path, help="local HTML snapshot file")
    parser.add_argument("--page-url", required=True, help="non-secret URL represented by the snapshot")
    parser.add_argument("--source-ref", help="stable source reference for the supplied snapshot")
    args = parser.parse_args(argv)

    try:
        html = args.snapshot.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        print("ERROR: cannot read local HTML snapshot: {}".format(error), file=errors)
        return 2

    source_ref = args.source_ref if args.source_ref is not None else args.snapshot.name
    try:
        inventory = discover_web_features(html, source_ref, args.page_url)
    except ValueError as error:
        print("ERROR: {}".format(error), file=errors)
        return 2

    print(json.dumps(inventory, indent=2, sort_keys=True), file=output)
    return 0
