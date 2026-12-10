#!/usr/bin/env python3
"""Generates ../../starter from ../../solution: each `# TODO n` block is replaced with a placeholder."""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOLUTION, STARTER = ROOT / "solution", ROOT / "starter"
SKIP = shutil.ignore_patterns(".env", ".venv", "__pycache__", "data", "results")

TODO_BLOCK = re.compile(r"^(?P<indent>[ \t]*)# TODO (?P<n>\d+) - (?P<title>[^\n]*)\n(?P<code>.*?)^[ \t]*# END TODO (?P=n)\n", re.M | re.S)
PLACEHOLDERS = {
    "1": "QUALITY_BARS = {}",
    "2": 'def local_metrics(location): raise NotImplementedError("TODO 2")',
    "7": "safe_switch_metric = None",
    "8": "RESERVATION_INSTRUCTION_V2 = RESERVATION_INSTRUCTION",
}


def placeholder(match):
    n = match["n"]
    statement = PLACEHOLDERS.get(n, f'raise NotImplementedError("TODO {n}")')
    return f"{match['indent']}# TODO {n} - {match['title']}\n{match['indent']}{statement}\n"


def main():
    shutil.rmtree(STARTER, ignore_errors=True)
    shutil.copytree(SOLUTION, STARTER, ignore=SKIP)
    found = []
    for path in STARTER.rglob("*.py"):
        source = path.read_text()
        found += TODO_BLOCK.findall(source)
        path.write_text(TODO_BLOCK.sub(placeholder, source))
    print(f"Generated starter/ with {len(found)} TODOs")


if __name__ == "__main__":
    main()
