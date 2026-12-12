"""The gate: run the library CLI on a frozen audit set and translate its exit code into a verdict.

Exit codes are the library's own, unchanged: 0 pass, 1 usage/schema, 2 threshold failure,
3 pass-with-findings (only under ``--strict``). The wrapper adds no opinion of its own — it exports
the table from the frozen manifest, calls ``reliability-lab evaluate``, and reads back the report.

    PYTHONPATH=src ./.venv/Scripts/python.exe -m alphaceiling.gate --study all --expect study/expected_exit_codes.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPECS = ROOT / "study"
RATINGS = ROOT / "data" / "audit"
REPORTS = ROOT / "artifacts" / "gate"

VERDICT = {0: "pass", 1: "usage error", 2: "threshold failure", 3: "pass with findings"}


def _cli() -> str:
    exe = Path(sys.executable).parent / ("reliability-lab.exe" if sys.platform == "win32" else "reliability-lab")
    if exe.exists():
        return str(exe)
    return "reliability-lab"


def run_study(study: str, strict: bool = False, n_resamples: int | None = None) -> dict:
    spec = SPECS / f"{study}.toml"
    ratings = RATINGS / f"{study}.parquet"
    report = REPORTS / f"{study}.json"
    for required in (spec, ratings):
        if not required.exists():
            raise FileNotFoundError(
                f"{required.relative_to(ROOT)} missing — run `python -m alphaceiling.specs` and "
                f"`python -m alphaceiling.export` first")
    REPORTS.mkdir(parents=True, exist_ok=True)

    cmd = [_cli(), "evaluate", str(spec), str(ratings), "--output", str(report)]
    if strict:
        cmd.append("--strict")
    if n_resamples:
        cmd += ["--n-resamples", str(n_resamples)]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    decision = VERDICT.get(proc.returncode, f"unknown ({proc.returncode})")
    alpha = low = None
    if report.exists():
        try:
            payload = json.loads(report.read_text(encoding="utf-8"))
            estimate = payload.get("estimates", {}).get("as_missing", {})
            alpha = estimate.get("alpha")
            gates = payload.get("gate") or payload.get("gates") or {}
            low = gates.get("min_low_observed") if isinstance(gates, dict) else None
        except Exception:
            pass

    result = {
        "study": study,
        "exit_code": proc.returncode,
        "decision": decision,
        "alpha": alpha,
        "report": str(report.relative_to(ROOT)),
        "stdout_tail": proc.stdout.strip().splitlines()[-12:],
        "stderr_tail": proc.stderr.strip().splitlines()[-4:],
    }
    print(f"{study:22s} alpha={alpha if alpha is None else round(float(alpha), 4)!s:8s} "
          f"exit={proc.returncode} {decision}")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the AlphaCeiling reliability gate.")
    parser.add_argument("--study", default="all", help="study name, or 'all'")
    parser.add_argument("--strict", action="store_true", help="pass --strict to the library CLI")
    parser.add_argument("--n-resamples", type=int, default=None)
    parser.add_argument("--expect", default=None,
                        help="JSON file of {study: expected exit code}; fail if any mismatch")
    parser.add_argument("--out", default=None, help="write the collected results to this JSON path")
    args = parser.parse_args(argv)

    names = sorted(p.stem for p in SPECS.glob("*.toml")) if args.study == "all" else [args.study]
    if not names:
        print("no study specs found — run `python -m alphaceiling.specs`", file=sys.stderr)
        return 1

    results = [run_study(n, strict=args.strict, n_resamples=args.n_resamples) for n in names]

    if args.out:
        Path(args.out).write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")

    if args.expect:
        expected = json.loads(Path(args.expect).read_text(encoding="utf-8"))
        mismatched = [r for r in results
                      if r["study"] in expected and r["exit_code"] != expected[r["study"]]]
        for r in mismatched:
            print(f"EXPECTED {expected[r['study']]} GOT {r['exit_code']} for {r['study']}", file=sys.stderr)
        if mismatched:
            return 1
        print(f"\nall {len(results)} gates match the expected exit codes")
        return 0

    return max(r["exit_code"] for r in results)


if __name__ == "__main__":
    raise SystemExit(main())
