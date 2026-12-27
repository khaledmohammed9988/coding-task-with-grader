"""Sorts the changes by day but not by time, so two on one day can count in the wrong order.

Fails: random
"""
from calendar import monthrange
from datetime import date, datetime, timedelta


def billing_date(start: date, period: int) -> date:
    """The first day of a period: the start date's day, or the last day of a month that is too short."""
    year, month = divmod(start.year * 12 + start.month - 1 + period - 1, 12)
    return date(year, month + 1, min(start.day, monthrange(year, month + 1)[1]))


def invoice(account: dict) -> dict:
    start = date.fromisoformat(account["start_date"])
    begin = billing_date(start, account["period"])
    end = billing_date(start, account["period"] + 1)
    length = (end - begin).days

    # The plan that counts from each changed day. A later change on the same day replaces an earlier one.
    offset = timedelta(minutes=account["utc_offset_minutes"])
    plan_from = {}
    changed_days = [
        ((datetime.strptime(change["at"], "%Y-%m-%dT%H:%M:%SZ") + offset).date(), change["plan"])
        for change in account["changes"]
    ]
    for day, plan in sorted(changed_days, key=lambda change: change[0]):
        plan_from[day] = plan

    runs = [(account["first_plan"], begin)]
    for day, plan in plan_from.items():
        if day >= end or plan == runs[-1][0]:
            continue
        if day <= begin:
            runs = [(plan, begin)]
        else:
            runs.append((plan, day))
    days = [(stop - first).days for (_, first), (_, stop) in zip(runs, runs[1:] + [(None, end)])]

    # A cost is in cents times the days of the period, which keeps it a whole number.
    costs = [account["prices_cents"][plan] * count for (plan, _), count in zip(runs, days)]
    total = (2 * sum(costs) + length) // (2 * length)
    amounts = [cost // length for cost in costs]
    by_lost_fraction = sorted(range(len(runs)), key=lambda index: -(costs[index] % length))
    for index in by_lost_fraction[:total - sum(amounts)]:
        amounts[index] += 1

    return {
        "billing_date": begin.isoformat(),
        "next_billing_date": end.isoformat(),
        "lines": [
            {"plan": plan, "from": first.isoformat(), "days": count, "amount_cents": amount}
            for (plan, first), count, amount in zip(runs, days, amounts)
        ],
        "total_cents": total,
    }
