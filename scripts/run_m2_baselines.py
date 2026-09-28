"""M2 preflight by default; model execution belongs to the user."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.evaluation.m2_protocol import preflight  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        nargs="?",
        default="preflight",
        choices=["preflight", "skeleton", "full"],
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--max-minutes", type=float)
    parser.add_argument("--bootstrap-replicates", type=int, default=200)
    parser.add_argument("--attempt", type=int, default=1)
    parser.add_argument("--skeleton-run")
    args = parser.parse_args(argv)
    if args.stage == "preflight":
        if args.execute or args.max_minutes is not None or args.skeleton_run:
            parser.error("preflight accepts no execution flag, budget or skeleton run")
        _, scope = preflight(ROOT)
        print(
            json.dumps(
                {
                    "status": "ready_for_user_run",
                    "model_fits": 0,
                    "scope_digest": scope["digest"],
                    "input": scope["input"],
                    "skeleton_year": scope["skeleton_year"],
                    "eligible_years": scope["eligible_years"],
                },
                indent=2,
            )
        )
        return 0
    if not args.execute or args.max_minutes is None:
        parser.error("model runs require --execute and --max-minutes")
    from src.evaluation.m2_baselines import prepare_run, supervise

    run = prepare_run(
        ROOT,
        args.stage,
        args.max_minutes,
        args.bootstrap_replicates,
        args.attempt,
        args.skeleton_run,
    )
    print(json.dumps({"run_id": run.name, "output_directory": str(run)}), flush=True)
    supervise(ROOT, run, args.max_minutes * 60)
    print(json.dumps({"status": "complete", "run_id": run.name}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
