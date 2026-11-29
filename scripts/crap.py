"""CRAP por função = CC² · (1 − cobertura)³ + CC, com cobertura por linha da função."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from radon.complexity import cc_visit

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 30.0


def main() -> int:
    cov = json.loads((ROOT / "coverage.json").read_text())["files"]
    rows = []
    for rel, info in cov.items():
        executed = set(info["executed_lines"])
        measured = executed | set(info["missing_lines"])
        for block in cc_visit((ROOT / rel).read_text()):
            lines = {n for n in range(block.lineno, block.endline + 1) if n in measured}
            c = len(lines & executed) / len(lines) if lines else 1.0
            crap = block.complexity**2 * (1 - c) ** 3 + block.complexity
            rows.append((crap, block.complexity, c, f"{rel}::{block.fullname}"))
    rows.sort(reverse=True)
    print("CRAP   CC  cobertura  função")
    for crap, cc, c, name in rows[:15]:
        print(f"{crap:5.1f} {cc:4d}  {c * 100:7.1f}%  {name}")
    worst = rows[0][0]
    print(f"\nMáximo CRAP: {worst:.1f} (limite {LIMIT}) · funções: {len(rows)}")
    return 0 if worst <= LIMIT else 1


if __name__ == "__main__":
    sys.exit(main())
