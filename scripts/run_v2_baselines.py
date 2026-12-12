"""v2 baselines. Default is a no-fit preflight; model runs belong to the user."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from configs.dataset_v2 import V2_FEATURES_FILE, V2_MANIFEST_FILE  # noqa: E402
from src.evaluation.v2_baselines import (  # noqa: E402
    compare_runs,
    load_v2,
    preflight,
    run_baseline,
)
from src.evaluation.v2_protocol import RUNS  # noqa: E402

RESULTS_DIR = ROOT / "reports" / "v2_baselines"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("preflight", help="Show folds and exclusions; fits nothing.")
    run = sub.add_parser("run", help="Fit and score one pre-registered run.")
    run.add_argument("--run", required=True, choices=sorted(RUNS))
    run.add_argument("--execute", action="store_true")
    run.add_argument("--replicates", type=int, default=200)
    run.add_argument("--attempt", type=int, default=1)
    compare = sub.add_parser("compare", help="Paired comparison of two runs.")
    compare.add_argument("--left", required=True)
    compare.add_argument("--right", required=True)
    compare.add_argument("--replicates", type=int, default=200)
    compare.add_argument(
        "--shared-rows",
        action="store_true",
        help="Compare only the test rows both runs scored (D-014 B_no_late).",
    )
    args = parser.parse_args(argv)

    if args.command in (None, "preflight"):
        frame, info = load_v2(V2_FEATURES_FILE, V2_MANIFEST_FILE)
        schedule = preflight(frame)
        print(json.dumps({"input": info, **schedule, "model_fits": 0}, indent=2))
        return 0
    if args.command == "run":
        if not args.execute:
            parser.error("model runs require --execute")
        out = run_baseline(
            args.run,
            V2_FEATURES_FILE,
            V2_MANIFEST_FILE,
            RESULTS_DIR,
            args.replicates,
            args.attempt,
        )
        print(json.dumps({"status": "complete", "output": str(out)}))
        return 0
    result = compare_runs(
        RESULTS_DIR / args.left,
        RESULTS_DIR / args.right,
        args.replicates,
        shared_rows_only=args.shared_rows,
    )
    out = RESULTS_DIR / f"compare-{args.left}-vs-{args.right}.json"
    with out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
