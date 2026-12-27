"""The hidden checks, with the expected answers written out. The sums behind the rounding cases are in comments.

Each check quotes the rule it tests, word for word, and is built around that rule. Every period outside
`month_length` has 30 days, and every amount outside the last three checks is a whole number of cents. So most
mistakes fail one check, and its name says where to look.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class Case:
    title: str
    account: dict
    invoice: dict


@dataclass(frozen=True)
class Check:
    name: str
    rule: str
    cases: tuple[Case, ...]


PRICES = {"basic": 3000, "pro": 6000, "team": 9000}  # 100, 200 and 300 cents a day in a 30-day period


def account(start_date, *changes, period=1, first_plan="basic", prices=PRICES, utc_offset_minutes=0):
    return {
        "start_date": start_date,
        "period": period,
        "first_plan": first_plan,
        "prices_cents": prices,
        "changes": [{"at": at, "plan": plan} for at, plan in changes],
        "utc_offset_minutes": utc_offset_minutes,
    }


def bill(billing_date, next_billing_date, total_cents, *lines):
    return {
        "billing_date": billing_date,
        "next_billing_date": next_billing_date,
        "lines": [dict(zip(("plan", "from", "days", "amount_cents"), line)) for line in lines],
        "total_cents": total_cents,
    }


def visible_examples() -> Check:
    path = Path(__file__).parents[1] / "task" / "examples.json"
    examples = json.loads(path.read_text(encoding="utf-8"))
    return Check("examples", "The examples show the format.", tuple(Case(**example) for example in examples))


HAND_WRITTEN = (
    Check("month_length", "A day costs the plan's monthly price divided by the number of days in that billing period.", (
        Case("31 days",
             account("2026-05-01", ("2026-05-11T12:00:00Z", "pro"), prices={"basic": 3100, "pro": 6200}),
             bill("2026-05-01", "2026-06-01", 5200, ("basic", "2026-05-01", 10, 1000), ("pro", "2026-05-11", 21, 4200))),
        Case("28 days",
             account("2026-02-01", ("2026-02-15T12:00:00Z", "pro"), prices={"basic": 2800, "pro": 5600}),
             bill("2026-02-01", "2026-03-01", 4200, ("basic", "2026-02-01", 14, 1400), ("pro", "2026-02-15", 14, 2800))),
        Case("28 days that start in January, a month of 31",
             account("2026-01-31", prices={"basic": 2800}),
             bill("2026-01-31", "2026-02-28", 2800, ("basic", "2026-01-31", 28, 2800))),
        Case("29 days, in a leap year",
             account("2028-02-01", ("2028-02-11T12:00:00Z", "pro"), prices={"basic": 2900, "pro": 5800}),
             bill("2028-02-01", "2028-03-01", 4800, ("basic", "2028-02-01", 10, 1000), ("pro", "2028-02-11", 19, 3800))),
        Case("a change in April, inside a period of 31 days that started in March",
             account("2026-03-15", ("2026-04-05T12:00:00Z", "pro"), prices={"basic": 3100, "pro": 6200}),
             bill("2026-03-15", "2026-04-15", 4100, ("basic", "2026-03-15", 21, 2100), ("pro", "2026-04-05", 10, 2000))),
    )),
    Check("billing_day", "If a month is too short for that day, the period starts on the month's last day.", (
        Case("from the 31st, back on 31 March after February",
             account("2026-01-31", period=3),
             bill("2026-03-31", "2026-04-30", 3000, ("basic", "2026-03-31", 30, 3000))),
        Case("from the 30th, 28 February to 30 March",
             account("2026-01-30", period=2),
             bill("2026-02-28", "2026-03-30", 3000, ("basic", "2026-02-28", 30, 3000))),
        Case("from the 29th, to the end of February",
             account("2026-01-29"),
             bill("2026-01-29", "2026-02-28", 3000, ("basic", "2026-01-29", 30, 3000))),
        Case("from the 30th, to 29 February in a leap year",
             account("2028-01-30"),
             bill("2028-01-30", "2028-02-29", 3000, ("basic", "2028-01-30", 30, 3000))),
        Case("from 31 August, across the new year and February",
             account("2026-08-31", period=8),
             bill("2027-03-31", "2027-04-30", 3000, ("basic", "2027-03-31", 30, 3000))),
    )),
    Check("local_day", "A change counts from the start of the customer's local day on which it was made, "
          "so that whole day is billed on the new plan.", (
        Case("00:30 on the 11th for the customer, still the 10th in UTC",
             account("2026-04-01", ("2026-04-10T22:30:00Z", "pro"), utc_offset_minutes=120),
             bill("2026-04-01", "2026-05-01", 5000, ("basic", "2026-04-01", 10, 1000), ("pro", "2026-04-11", 20, 4000))),
        Case("midnight, the first moment of the 11th for the customer",
             account("2026-04-01", ("2026-04-10T22:00:00Z", "pro"), utc_offset_minutes=120),
             bill("2026-04-01", "2026-05-01", 5000, ("basic", "2026-04-01", 10, 1000), ("pro", "2026-04-11", 20, 4000))),
        Case("22:00 on the 10th for the customer, already the 11th in UTC",
             account("2026-04-01", ("2026-04-11T03:00:00Z", "pro"), utc_offset_minutes=-300),
             bill("2026-04-01", "2026-05-01", 5100, ("basic", "2026-04-01", 9, 900), ("pro", "2026-04-10", 21, 4200))),
        Case("00:15 on the 21st, five and a half hours ahead of UTC",
             account("2026-04-01", ("2026-04-20T18:45:00Z", "pro"), utc_offset_minutes=330),
             bill("2026-04-01", "2026-05-01", 4000, ("basic", "2026-04-01", 20, 2000), ("pro", "2026-04-21", 10, 2000))),
        Case("00:30 on the next billing date, so it belongs to the next invoice",
             account("2026-04-01", ("2026-04-30T22:30:00Z", "pro"), utc_offset_minutes=120),
             bill("2026-04-01", "2026-05-01", 3000, ("basic", "2026-04-01", 30, 3000))),
    )),
    Check("first_day", "No line has zero days.", (
        Case("a change on the first day",
             account("2026-04-01", ("2026-04-01T09:00:00Z", "pro")),
             bill("2026-04-01", "2026-05-01", 6000, ("pro", "2026-04-01", 30, 6000))),
        Case("a change on the first day and another on the 16th",
             account("2026-04-01", ("2026-04-01T09:00:00Z", "pro"), ("2026-04-16T09:00:00Z", "team")),
             bill("2026-04-01", "2026-05-01", 7500, ("pro", "2026-04-01", 15, 3000), ("team", "2026-04-16", 15, 4500))),
    )),
    Check("same_day", "If several changes fall on one local day, only the last one made counts.", (
        Case("pro in the morning, team in the afternoon",
             account("2026-04-01", ("2026-04-11T09:00:00Z", "pro"), ("2026-04-11T15:00:00Z", "team")),
             bill("2026-04-01", "2026-05-01", 7000, ("basic", "2026-04-01", 10, 1000), ("team", "2026-04-11", 20, 6000))),
        Case("team in the morning, pro in the afternoon",
             account("2026-04-01", ("2026-04-11T09:00:00Z", "team"), ("2026-04-11T15:00:00Z", "pro")),
             bill("2026-04-01", "2026-05-01", 5000, ("basic", "2026-04-01", 10, 1000), ("pro", "2026-04-11", 20, 4000))),
    )),
    Check("any_order", "The changes can be listed in any order.", (
        Case("the newest first",
             account("2026-04-01", ("2026-04-21T12:00:00Z", "team"), ("2026-04-11T12:00:00Z", "pro")),
             bill("2026-04-01", "2026-05-01", 6000,
                  ("basic", "2026-04-01", 10, 1000), ("pro", "2026-04-11", 10, 2000), ("team", "2026-04-21", 10, 3000))),
        Case("the last change first",
             account("2026-04-01", ("2026-04-26T12:00:00Z", "basic"), ("2026-04-06T12:00:00Z", "pro"), ("2026-04-16T12:00:00Z", "team")),
             bill("2026-04-01", "2026-05-01", 6000,
                  ("basic", "2026-04-01", 5, 500), ("pro", "2026-04-06", 10, 2000),
                  ("team", "2026-04-16", 10, 3000), ("basic", "2026-04-26", 5, 500))),
    )),
    Check("earlier_change", "A plan stays in force until the next change, also in later periods.", (
        Case("a change in the period before",
             account("2026-03-01", ("2026-03-15T12:00:00Z", "pro"), period=2),
             bill("2026-04-01", "2026-05-01", 6000, ("pro", "2026-04-01", 30, 6000))),
        Case("a change in the period before and one in this period",
             account("2026-03-01", ("2026-03-15T12:00:00Z", "pro"), ("2026-04-16T12:00:00Z", "basic"), period=2),
             bill("2026-04-01", "2026-05-01", 4500, ("pro", "2026-04-01", 15, 3000), ("basic", "2026-04-16", 15, 1500))),
        Case("a change after this period",
             account("2026-04-01", ("2026-05-05T12:00:00Z", "pro")),
             bill("2026-04-01", "2026-05-01", 3000, ("basic", "2026-04-01", 30, 3000))),
    )),
    Check("same_plan", "A change to the plan already in force changes nothing.", (
        Case("from basic to basic",
             account("2026-04-01", ("2026-04-11T12:00:00Z", "basic")),
             bill("2026-04-01", "2026-05-01", 3000, ("basic", "2026-04-01", 30, 3000))),
        Case("to pro, and to pro again ten days later",
             account("2026-04-01", ("2026-04-11T12:00:00Z", "pro"), ("2026-04-21T12:00:00Z", "pro")),
             bill("2026-04-01", "2026-05-01", 5000, ("basic", "2026-04-01", 10, 1000), ("pro", "2026-04-11", 20, 4000))),
    )),
    Check("lines_add_up", "The lines add up to the total. Round every line down first, then give the missing cents, one each, "
          "to the lines that lost the largest fraction of a cent. Between equal fractions, the earlier line comes first.", (
        # 7 x 499 / 30 = 116.43 and 23 x 599 / 30 = 459.23. Together 575.67, so 576: one cent goes to .43
        Case("both lines round down, but the total rounds up",
             account("2026-04-01", ("2026-04-08T12:00:00Z", "pro"), prices={"basic": 499, "pro": 599}),
             bill("2026-04-01", "2026-05-01", 576, ("basic", "2026-04-01", 7, 117), ("pro", "2026-04-08", 23, 459))),
        # 4 x 799 / 30 = 106.53 and 26 x 999 / 30 = 865.80. Together 972.33, so 972: one cent goes to .80
        Case("both lines round up, but the total rounds down",
             account("2026-04-01", ("2026-04-05T12:00:00Z", "pro"), prices={"basic": 799, "pro": 999}),
             bill("2026-04-01", "2026-05-01", 972, ("basic", "2026-04-01", 4, 106), ("pro", "2026-04-05", 26, 866))),
        # 4 x 501 / 30 = 66.80 and 26 x 999 / 30 = 865.80. Together 932.60, so 933: a cent for each line
        Case("two cents are missing, one for each line",
             account("2026-04-01", ("2026-04-05T12:00:00Z", "pro"), prices={"basic": 501, "pro": 999}),
             bill("2026-04-01", "2026-05-01", 933, ("basic", "2026-04-01", 4, 67), ("pro", "2026-04-05", 26, 866))),
        # 15 x 499 / 30 = 249.50 and 15 x 999 / 30 = 499.50. Together 749: the earlier line gets the cent
        Case("two lines lost half a cent each",
             account("2026-04-01", ("2026-04-16T12:00:00Z", "pro"), prices={"basic": 499, "pro": 999}),
             bill("2026-04-01", "2026-05-01", 749, ("basic", "2026-04-01", 15, 250), ("pro", "2026-04-16", 15, 499))),
    )),
    Check("exact_cents", "The total is the exact cost of all the days, rounded to a whole cent.", (
        # 5 x 599 / 30 = 99.8333... and 25 x 1250 / 30 = 1041.6666... Together exactly 1141.5, so 1142
        Case("two endless fractions that make exactly half a cent",
             account("2026-04-01", ("2026-04-06T12:00:00Z", "pro"), prices={"basic": 599, "pro": 1250}),
             bill("2026-04-01", "2026-05-01", 1142, ("basic", "2026-04-01", 5, 100), ("pro", "2026-04-06", 25, 1042))),
    )),
    Check("half_cent", "Exactly half a cent rounds up.", (
        # 15 x 499 / 30 = 249.5 and 15 x 1250 / 30 = 625. Together 874.5, so 875
        Case("874.5 cents",
             account("2026-04-01", ("2026-04-16T12:00:00Z", "pro"), prices={"basic": 499, "pro": 1250}),
             bill("2026-04-01", "2026-05-01", 875, ("basic", "2026-04-01", 15, 250), ("pro", "2026-04-16", 15, 625))),
        # 5 x 2500 / 30 = 416.67 and 25 x 1099 / 30 = 915.83. Together 1332.5, so 1333: a cent for each line
        Case("1332.5 cents",
             account("2026-04-01", ("2026-04-06T12:00:00Z", "pro"), prices={"basic": 2500, "pro": 1099}),
             bill("2026-04-01", "2026-05-01", 1333, ("basic", "2026-04-01", 5, 417), ("pro", "2026-04-06", 25, 916))),
    )),
)
