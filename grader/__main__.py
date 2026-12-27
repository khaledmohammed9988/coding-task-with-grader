"""Grade one submission and print a JSON report. Exit code 0 is a pass, 1 is a fail, 2 means that it could not run."""
import argparse
import json
from pathlib import Path

from .grade import all_checks, grade

REFERENCE = Path(__file__).with_name("reference.py")


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m grader", description=__doc__)
    parser.add_argument("submission", type=Path, help="the solver's solution.py")
    parser.add_argument("--seeds", type=int, default=5, help="seeds of 200 random accounts each (default: 5)")
    parser.add_argument("--seconds", type=float, default=30, help="time limit for the whole run (default: 30)")
    options = parser.parse_args()
    if not options.submission.is_file():
        parser.error(f"no such file: {options.submission}")
    checks = all_checks(options.seeds)
    try:
        if not grade(REFERENCE, checks[:1], options.seconds)["passed"]:
            raise OSError("the reference solution fails here too")
        report = grade(options.submission, checks, options.seconds)
    except OSError as error:
        parser.error(f"submissions can't run on this computer: {error}")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
