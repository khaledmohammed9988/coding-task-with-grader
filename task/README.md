# Task: invoice a month in which the plan changed

A customer pays for a subscription by the month and can switch to another plan at any time. Write the function that produces the invoice for one billing period.

Put your code in `solution.py`. Keep the function's name, and use only the standard library. The code is graded with Python 3.12, and about 1,000 invoices have to be ready within 30 seconds.

## What you get

`invoice(account)` receives one dictionary:

| Key | Meaning |
|---|---|
| `start_date` | The customer's first day, such as `"2026-01-31"` |
| `period` | Which billing period to invoice. `1` is the first |
| `first_plan` | The plan before any change |
| `prices_cents` | The monthly price of every plan, in whole cents |
| `changes` | The plan changes, each with `at`, a time in UTC such as `"2026-04-11T12:00:00Z"`, and `plan` |
| `utc_offset_minutes` | The customer's local time minus UTC, the same all year. `120` is two hours ahead of UTC |

The input is always valid. In the customer's local time, no change is earlier than the first day. No two changes have the same time.

## What you return

```json
{
  "billing_date": "2026-04-01",
  "next_billing_date": "2026-05-01",
  "lines": [
    {"plan": "basic", "from": "2026-04-01", "days": 10, "amount_cents": 1000},
    {"plan": "pro", "from": "2026-04-11", "days": 20, "amount_cents": 4000}
  ],
  "total_cents": 5000
}
```

Use exactly these keys. Days and cents are whole numbers (`int`), and dates are text.

## Rules

**Billing periods**

1. Every period starts on the start date's day of the month. If a month is too short for that day, the period starts on the month's last day. A customer who starts on 31 January is billed on 28 February, 31 March and 30 April.
2. A period runs until the day before the next one starts.

**Plan changes**

3. A change counts from the start of the customer's local day on which it was made, so that whole day is billed on the new plan.
4. If several changes fall on one local day, only the last one made counts.
5. The changes can be listed in any order.
6. A plan stays in force until the next change, also in later periods.
7. A change to the plan already in force changes nothing.

**Lines**

8. Write one line for each run of days on one plan, in date order. No line has zero days.

**Money**

9. A day costs the plan's monthly price divided by the number of days in that billing period.
10. The total is the exact cost of all the days, rounded to a whole cent. Exactly half a cent rounds up.
11. The lines add up to the total. Round every line down first, then give the missing cents, one each, to the lines that lost the largest fraction of a cent. Between equal fractions, the earlier line comes first.

## Try it

```bash
python try_examples.py
```

The examples show the format. They do not cover every rule.
