from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from agent import organize_files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent", description="Simple LLM file organizer")
    parser.add_argument("path", help="directory path")
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--include-hidden", action="store_true")
    parser.add_argument("--model", default=None)
    parser.add_argument("--execute", action="store_true", help="actually move files (default: just show plan)")

    args = parser.parse_args(argv)

    try:
        result: Any = organize_files(
            args.path, 
            limit=int(args.limit), 
            include_hidden=bool(args.include_hidden), 
            model=args.model,
            execute=bool(args.execute)
        )
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())