"""A second correct solution, written another way: one day at a time, with exact fractions."""
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from itertools import groupby
from math import floor


def period_start(start, period):
    months = start.month - 1 + period - 1
    first = date(start.year + months // 12, months % 12 + 1, 1)
    next_month = (first + timedelta(days=32)).replace(day=1)
    return min(first + timedelta(days=start.day - 1), next_month - timedelta(days=1))


def invoice(account):
    start = date.fromisoformat(account["start_date"])
    begin, end = (period_start(start, account["period"] + step) for step in (0, 1))
    zone = timezone(timedelta(minutes=account["utc_offset_minutes"]))
    changes = [
        (datetime.fromisoformat(change["at"].replace("Z", "+00:00")).astimezone(zone), change["plan"])
        for change in account["changes"]
    ]

    def plan_on(day):
        made = [change for change in changes if change[0].date() <= day]
        return max(made)[1] if made else account["first_plan"]

    calendar = [begin + timedelta(days=number) for number in range((end - begin).days)]
    lines, exact = [], []
    for plan, group in groupby(calendar, key=plan_on):
        run = list(group)
        cost = sum(Fraction(account["prices_cents"][plan], len(calendar)) for _ in run)
        exact.append(cost)
        lines.append({"plan": plan, "from": run[0].isoformat(), "days": len(run), "amount_cents": floor(cost)})

    total = floor(sum(exact) + Fraction(1, 2))
    while sum(line["amount_cents"] for line in lines) < total:
        lost = [cost - line["amount_cents"] for cost, line in zip(exact, lines)]
        lines[lost.index(max(lost))]["amount_cents"] += 1

    return {
        "billing_date": begin.isoformat(),
        "next_billing_date": end.isoformat(),
        "lines": lines,
        "total_cents": total,
    }
