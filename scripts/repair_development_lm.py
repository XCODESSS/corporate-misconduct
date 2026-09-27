"""Development-only LM repair; no training or historical-test operations."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.features.lm_repair import build, check, inspect  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["inspect", "build", "check"])
    parser.add_argument("--run-id")
    args = parser.parse_args(argv)
    if (args.stage == "inspect") == bool(args.run_id):
        parser.error("inspect takes no run ID; build/check require --run-id")
    if args.stage == "inspect":
        path = inspect(ROOT)
        summary = json.loads((path / "inspection.json").read_text(encoding="utf-8"))
        print(json.dumps({"run_id": path.name, **summary}))
        return 0 if summary["status"] == "ready_to_build" else 2
    if args.stage == "build":
        print(json.dumps({"candidate": str(build(ROOT, args.run_id))}))
    else:
        print(json.dumps(check(ROOT, args.run_id)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
