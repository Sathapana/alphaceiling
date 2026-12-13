"""Render the gate results as a GitHub step summary (and echo them to stdout for logs)."""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "artifacts" / "gate" / "results.json"


def main() -> int:
    if not RESULTS.exists():
        print("no gate results found")
        return 0
    rows = json.loads(RESULTS.read_text(encoding="utf-8"))
    lines = ["## Reliability gate", "",
             "| study | alpha | exit | decision |", "| :--- | ---: | ---: | :--- |"]
    for r in rows:
        alpha = r.get("alpha")
        shown = "—" if alpha is None else f"{float(alpha):.4f}"
        lines.append(f"| {r['study']} | {shown} | {r['exit_code']} | {r['decision']} |")
    text = "\n".join(lines)
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
