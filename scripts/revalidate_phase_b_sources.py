"""Revalidate frozen response bytes offline into a separate immutable report."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import recover_phase_b_sources as recovery


def verify_original(run):
    complete_hash = recovery.sha(run / "complete.json")
    completion = recovery.read(run / "complete.json")
    for name, expected in completion["hashes"].items():
        if recovery.sha(recovery.safe_path(run, name)) != expected:
            raise ValueError(f"Original artifact changed: {name}")
    return complete_hash, completion


def revalidate(run, output, validator=None):
    original_hash, completion = verify_original(run)
    metadata = recovery.read(run / "source_metadata.json")
    binding = recovery.read(run / "input_binding.json")
    admitted = {r["request_id"]: r for r in binding["request_manifest"]["requests"]}
    if len(metadata) != completion["http_attempts"]:
        raise ValueError("Attempt count differs from completion")
    if output.resolve() == run.resolve() or output.resolve().is_relative_to(
        run.resolve()
    ):
        raise ValueError("Revalidation output must be outside original run")
    output.mkdir(parents=True, exist_ok=False)
    (output / "parses").mkdir()
    results = []
    for record in metadata:
        request = admitted[record["request_id"]]
        if record["cik"] != request["cik"] or record["url"] != request["url"]:
            raise ValueError("Unexpected scope in saved attempt")
        result = {
            "attempt": record["attempt"],
            "request_id": record["request_id"],
            "cik": record["cik"],
            "url": record["url"],
            "previous_usable": bool(record.get("usable")),
            "usable": False,
            "parser_version": recovery.PARSER,
            "source_publication_precision": "unverified",
        }
        if record.get("status") != 200 or not record.get("complete"):
            result["reason"] = record.get(
                "validation_error", "Incomplete/non-200 response"
            )
        else:
            body = recovery.safe_path(run, record["source_file"])
            if (
                body.stat().st_size > recovery.MAX_BYTES
                or recovery.sha(body) != record["sha256"]
            ):
                raise ValueError("Source body identity/size mismatch")
            result.update(
                source_file=record["source_file"],
                sha256=record["sha256"],
                bytes=body.stat().st_size,
            )
            if validator is None:
                target = output / "parses" / f"{record['attempt']:03}.json"
                parsed = recovery.supervise_command(
                    [
                        recovery.sys.executable,
                        str(Path(recovery.__file__).resolve()),
                        "_parse",
                        record["url"],
                        str(body),
                        str(run / "attempts" / f"{record['attempt']:03}-outcome.json"),
                        str(target),
                    ],
                    target,
                    35,
                )
            else:
                parsed = validator(record["url"], body, record.get("headers", {}))
            result["usable"] = bool(parsed.get("complete"))
            if result["usable"]:
                result["document_type"] = parsed["document_type"]
            else:
                result["reason"] = parsed.get("error", "Parser failed")
        results.append(result)
    after_hash, after_completion = verify_original(run)
    if (after_hash, after_completion) != (original_hash, completion):
        raise ValueError("Original run changed during revalidation")
    summary = {
        "status": "offline_content_revalidation_complete",
        "network_requests": 0,
        "original_run": str(run.resolve()),
        "original_completion_sha256": original_hash,
        "original_artifacts_verified": len(completion["hashes"]),
        "parser_version": recovery.PARSER,
        "collector_sha256": recovery.sha(Path(recovery.__file__)),
        "revalidator_sha256": recovery.sha(Path(__file__)),
        "response_count": len(results),
        "previous_usable": sum(r["previous_usable"] for r in results),
        "usable_documents": sum(r["usable"] for r in results),
        "document_types": dict(
            Counter(r["document_type"] for r in results if r["usable"])
        ),
        "newly_usable": sum(r["usable"] and not r["previous_usable"] for r in results),
        "feasibility_validated": False,
        "remaining_failures": [r for r in results if not r["usable"]],
    }
    recovery.write(output / "source_metadata.json", results)
    recovery.write(output / "summary.json", summary)
    with (output / "REVALIDATION.md").open("x", encoding="utf-8") as stream:
        stream.write(
            "# Offline content revalidation\n\n"
            f"Parser: {recovery.PARSER}. Live requests: zero.\n\n"
            f"Usable documents: {summary['usable_documents']}/{len(results)} "
            f"(previously {summary['previous_usable']}); "
            f"newly usable: {summary['newly_usable']}.\n\n"
            f"Original run: `{run.name}`. All "
            f"{len(completion['hashes'])} original artifact hashes verified "
            "before and after parsing. Original files were preserved.\n\n"
            "HTML validation now parses document structure and visible text, "
            "allowing omitted end tags. Acquisition completeness, media type "
            "and source hashes remain required. Redirect responses are not "
            "followed offline. Event linkage, first-public-signal dates, "
            "label availability, financial fact identity/extraction and "
            "independent review remain pending. This does not validate "
            "prospective feasibility or authorize another collection window.\n"
        )
    recovery.write(
        output / "complete.json",
        {
            "status": summary["status"],
            "network_requests": 0,
            "original_completion_sha256": original_hash,
            "hashes": {
                p.relative_to(output).as_posix(): recovery.sha(p)
                for p in sorted(output.rglob("*"))
                if p.is_file()
            },
        },
    )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    if not run.is_relative_to(recovery.ROOT / "reports/prospective_feasibility"):
        parser.error("Run must be in reports/prospective_feasibility")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = run.parent / f"revalidation-{stamp}-{run.name}"
    summary = revalidate(run, output)
    print(f"Report: {output}")
    print(
        f"Usable: {summary['usable_documents']}/{summary['response_count']}; "
        f"newly usable: {summary['newly_usable']}; network requests: 0"
    )


if __name__ == "__main__":
    main()
