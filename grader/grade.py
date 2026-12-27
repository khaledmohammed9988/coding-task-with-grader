"""Grade one submission: run every check, then give one verdict."""
from __future__ import annotations

from pathlib import Path
from reprlib import repr as short

from .cases import HAND_WRITTEN, Case, Check, visible_examples
from .random_accounts import random_accounts
from .reference import invoice as reference
from .run import collect

ACCOUNTS_PER_SEED = 200


def random_check(seeds: int) -> Check:
    return Check("random", "All the rules at once, compared with the reference.", tuple(
        Case(f"seed {seed}, account {number}", account, reference(account))
        for seed in range(1, seeds + 1)
        for number, account in enumerate(random_accounts(seed, ACCOUNTS_PER_SEED), start=1)
    ))


def all_checks(seeds: int = 5) -> list[Check]:
    return [visible_examples(), *HAND_WRITTEN, random_check(seeds)]


def grade(submission: Path, checks: list[Check], seconds: float = 30) -> dict:
    results = collect(submission, [case.account for check in checks for case in check.cases], seconds)
    report = []
    for check in checks:
        mine, results = results[:len(check.cases)], results[len(check.cases):]
        faults = [(case.title, fault(case.invoice, result)) for case, result in zip(check.cases, mine)]
        faults = [f"{title}: {reason}" for title, reason in faults if reason is not None]
        entry = {"check": check.name, "passed": not faults, "cases": len(check.cases), "failed": len(faults)}
        if faults:
            entry |= {"rule": check.rule, "first_fault": faults[0]}
        report.append(entry)
    return {"passed": all(entry["passed"] for entry in report), "checks": report}


def fault(expected: dict, result: dict) -> str | None:
    """Only an answer that equals the expected one gives None. Everything else gives a reason."""
    if "answer" in result:
        return difference(expected, result["answer"])
    return f"no invoice: {str(result.get('problem'))[:300]}"


def difference(expected: object, received: object, where: str = "") -> str | None:
    """Say where two answers part. Types count: 5000.0 and True are not whole numbers of cents."""
    if type(received) is not type(expected):
        return f"{where or 'the answer'} is {short(received)}, expected {short(expected)}"
    if isinstance(expected, dict):
        if received.keys() != expected.keys():
            return f"{where or 'the answer'} has the keys {', '.join(sorted(received))}, expected {', '.join(sorted(expected))}"
        parts = [(expected[key], received[key], f"{where}.{key}" if where else key) for key in expected]
    elif isinstance(expected, list):
        if len(received) != len(expected):
            return f"{where} has {len(received)} items, expected {len(expected)}"
        parts = [(left, right, f"{where}[{index}]") for index, (left, right) in enumerate(zip(expected, received))]
    else:
        return None if received == expected else f"{where} is {short(received)}, expected {short(expected)}"
    return next((found for part in parts if (found := difference(*part)) is not None), None)
