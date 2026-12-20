"""Run the first N collected tests (same order as pytest). Used for regression isolation."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args or not args[0].isdigit():
        print("usage: pytest_prefix.py <count> [extra pytest args...]", file=sys.stderr)
        return 2
    count = int(args[0])
    extra = args[1:]
    collect = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "--ignore=tests/hardware"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    nodeids = [line.strip() for line in collect.stdout.splitlines() if "::" in line]
    if count > len(nodeids):
        print(f"only {len(nodeids)} tests collected", file=sys.stderr)
        return 2
    selected = nodeids[:count]
    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=short", *extra[:1], *selected, *extra[1:]]
    print(f"running {len(selected)} tests (through {selected[-1]})", flush=True)
    return subprocess.run(cmd, cwd=ROOT).returncode  # noqa: S603


if __name__ == "__main__":
    sys.exit(main())
