"""Random accounts that mix the rules: short months, late hours, busy days and changes listed out of order.

Python promises that `random()` gives the same numbers for the same seed in every version. It does not
promise that for `randrange`, `choice` or `shuffle`, so only `random()` is used here.
"""
from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, time, timedelta
import random

from .reference import billing_date

PLANS = ("basic", "pro", "team")
OFFSETS = (-600, -300, -210, 0, 60, 120, 180, 330, 345, 540, 840)
DAY = 24 * 60 * 60


def random_accounts(seed: int, count: int) -> list[dict]:
    source = random.Random(seed)
    return [random_account(source) for _ in range(count)]


def random_account(source: random.Random) -> dict:
    def below(number: int) -> int:
        return int(source.random() * number)

    def pick(options: tuple):
        return options[below(len(options))]

    year, month = 2024 + below(5), 1 + below(12)
    day = pick((1 + below(28), 29, 30, 31))
    start = date(year, month, min(day, monthrange(year, month)[1]))
    period = 1 + below(14)
    begin, end = billing_date(start, period), billing_date(start, period + 1)
    offset = pick(OFFSETS)

    changes = {}
    day, second = begin, 0
    for _ in range(below(6)):
        choice = source.random()
        if choice < 0.6:
            day = begin + timedelta(days=below((end - begin).days))
        elif choice < 0.7:
            day = start + timedelta(days=below((end - start).days + 5))
        # otherwise one more change on the same day
        # often the first or last second of a day, or within a minute of the change before
        second = pick((0, DAY - 1, (second + 1 + below(59)) % DAY, below(DAY), below(DAY)))
        local = datetime.combine(day, time()) + timedelta(seconds=second)
        changes[(local - timedelta(minutes=offset)).strftime("%Y-%m-%dT%H:%M:%SZ")] = pick(PLANS)

    return {
        "start_date": start.isoformat(),
        "period": period,
        "first_plan": pick(PLANS),
        "prices_cents": {plan: pick((1, 5, 50)) * (1 + below(400)) for plan in PLANS},
        "changes": sorted(({"at": at, "plan": plan} for at, plan in changes.items()), key=lambda _: source.random()),
        "utc_offset_minutes": offset,
    }
