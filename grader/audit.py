"""Grade the solutions in this repository and print the table that the README shows.

The exit code is 1 if a correct solution fails, or if a wrong one doesn't fail in the way its own first lines say.
"""
from __future__ import annotations

import ast
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .cases import HAND_WRITTEN
from .grade import all_checks, grade

ROOT = Path(__file__).parents[1]
CORRECT = (ROOT / "grader" / "reference.py", ROOT / "solutions" / "day_by_day.py")
WRONG = tuple(sorted((ROOT / "solutions" / "wrong").glob("*.py")))
NAMES = [check.name for check in HAND_WRITTEN]


@dataclass(frozen=True)
class Outcome:
    path: Path
    examples_passed: bool
    failed: list[str]  # hand-written checks
    random_failed: int
    random_cases: int

    @property
    def passed(self) -> bool:
        return self.examples_passed and not self.failed and not self.random_failed

    @property
    def docstring(self) -> list[str]:
        """The mistake in one sentence, and the check that has to catch it."""
        return ast.get_docstring(ast.parse(self.path.read_text(encoding="utf-8"))).split("\n\nFails: ")

    @property
    def expected(self) -> list[str]:
        named = self.docstring[1]
        return {"every hidden check": NAMES, "random": []}.get(named, [named])

    @property
    def as_stated(self) -> bool:
        return self.examples_passed and self.failed == self.expected and self.random_failed > 0


def run_audit() -> tuple[list[Outcome], list[Outcome]]:
    checks = all_checks()

    def outcome(path: Path) -> Outcome:
        examples, *written, mixed = grade(path, checks)["checks"]
        return Outcome(path, examples["passed"], [entry["check"] for entry in written if not entry["passed"]], mixed["failed"], mixed["cases"])

    with ThreadPoolExecutor(2) as pool:
        outcomes = list(pool.map(outcome, CORRECT + WRONG))

    def position(item: Outcome) -> int:
        """In the order of the checks, then those that fail none of them or several."""
        return NAMES.index(item.failed[0]) if len(item.failed) == 1 else len(NAMES) + len(item.failed)

    return outcomes[:len(CORRECT)], sorted(outcomes[len(CORRECT):], key=position)


def table(wrong: list[Outcome]) -> str:
    lines = ["| Wrong solution | Its mistake | Hand-written check it fails | Random accounts it fails |", "|---|---|---|---:|"]
    for item in wrong:
        failed = "all of them" if item.failed == NAMES else ", ".join(f"`{name}`" for name in item.failed) or "none"
        link = f"[`{item.path.stem}`]({item.path.relative_to(ROOT).as_posix()})"
        lines.append(f"| {link} | {item.docstring[0]} | {failed} | {item.random_failed:,} of {item.random_cases:,} |")
    return "\n".join(lines)


def main() -> int:
    correct, wrong = run_audit()
    print(table(wrong))
    problems = [f"{item.path.name} is correct but fails" for item in correct if not item.passed]
    problems += [f"{item.path.name} doesn't fail as stated: {item}" for item in wrong if not item.as_stated]
    print(*(problems or [f"\n{len(correct)} correct solutions pass. {len(wrong)} wrong ones fail as stated."]), sep="\n")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
