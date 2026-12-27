# A coding task and its grader

One programming task with everything needed to score it: the instructions, a reference solution, hidden checks, and a grader that runs each submission in its own process.

The repository also holds thirteen wrong solutions. Each one has a realistic mistake and passes the visible examples, and the grader rejects them all. Two correct solutions, written in different styles, pass.

## The task

A customer pays for a subscription by the month and can switch to another plan at any time. The solver writes the function that produces the invoice for one billing period.

A customer on a plan of 30.00 a month moves to one of 60.00 on the 11th. In a period of 30 days that is 10 days for 10.00 and 20 days for 40.00, so the invoice is 50.00. The difficulty is in the details: short months, the customer's time zone, several changes on one day, and cents that have to add up. The [instructions](task/README.md) state all of them in eleven rules.

## What the grader catches

| Wrong solution | Its mistake | Hand-written check it fails | Random accounts it fails |
|---|---|---|---:|
| [`thirty_day_months`](solutions/wrong/thirty_day_months.py) | Divides the monthly price by 30, whatever the length of the period. | `month_length` | 634 of 1,000 |
| [`drifting_billing_day`](solutions/wrong/drifting_billing_day.py) | Counts each period from the one before, so after February the 31st stays the 28th. | `billing_day` | 439 of 1,000 |
| [`utc_date`](solutions/wrong/utc_date.py) | Takes the day of a change from the UTC time, not from the customer's clock. | `local_day` | 323 of 1,000 |
| [`empty_first_line`](solutions/wrong/empty_first_line.py) | Keeps a line of zero days when the plan changes on the first day of the period. | `first_day` | 213 of 1,000 |
| [`first_change_of_day`](solutions/wrong/first_change_of_day.py) | Of two changes on one day, keeps the first. | `same_day` | 262 of 1,000 |
| [`list_order`](solutions/wrong/list_order.py) | Trusts the changes to be listed in order of time. | `any_order` | 449 of 1,000 |
| [`forgets_earlier_changes`](solutions/wrong/forgets_earlier_changes.py) | Starts every period on the customer's first plan. | `earlier_change` | 93 of 1,000 |
| [`splits_same_plan`](solutions/wrong/splits_same_plan.py) | Starts a new line for a change to the plan already in force. | `same_plan` | 401 of 1,000 |
| [`lines_rounded_alone`](solutions/wrong/lines_rounded_alone.py) | Rounds every line on its own and adds the rounded lines up. | `lines_add_up` | 148 of 1,000 |
| [`float_money`](solutions/wrong/float_money.py) | Multiplies a daily price in floating point, which can land just below half a cent. | `exact_cents` | 15 of 1,000 |
| [`half_to_even`](solutions/wrong/half_to_even.py) | Uses Python's round(), which takes half a cent to the nearest even number. | `half_cent` | 3 of 1,000 |
| [`sorted_by_day_only`](solutions/wrong/sorted_by_day_only.py) | Sorts the changes by day but not by time, so two on one day can count in the wrong order. | none | 128 of 1,000 |
| [`memorised_examples`](solutions/wrong/memorised_examples.py) | Returns the stored answers to the visible examples and guesses the rest. | all of them | 1,000 of 1,000 |

`python -m grader.audit` prints this table, and a test fails if the README shows another one. Two rows are worth a closer look:

- `half_to_even` fails on only 3 of 1,000 random accounts, so random tests alone could miss it. The hand-written check for that rule can't.
- `sorted_by_day_only` passes every hand-written check, because it takes two rules at once to show the mistake. The random accounts mix the rules and catch it.

## Why a failed check means something

- Every hand-written check quotes the rule it tests from the instructions, word for word, and a test fails if the two differ.
- Each of them is built around one rule, so its name says where to look. For every one there is a wrong solution that no other hand-written check catches.
- The expected answers are written out in [`cases.py`](grader/cases.py), with the sums behind the rounding cases in comments, so you can check them without running anything.
- For the random accounts, the reference counts in whole numbers and the second solution goes day by day with exact fractions. The two have to agree on every account.
- The submission receives the accounts and nothing else. The comparison happens outside its process, so nothing it prints or returns can claim a pass.
- A crash, an endless loop, a missing key, or `5000.0` instead of `5000` is a failure, and the report says which.
- The grader first runs its own reference in the same way. If that fails, the computer is at fault, and the submission gets no verdict.

## Run it

Python 3.10 or newer, with no packages to install. The instructions promise solvers Python 3.12, which is also the version in the Docker image.

```bash
python -m grader path/to/solution.py      # a JSON report; exit code 0 is a pass, 1 a fail, 2 no verdict
python -m grader.audit                    # grades the solutions in this repository
python -m unittest discover -s tests -v
```

For code that you don't trust, use the Docker image. The submission then has no network and runs as a user that can't open the grader's files.

```bash
docker build -t coding-task-grader .
docker run --rm --network none -v "$PWD/solutions:/submission:ro" coding-task-grader /submission/day_by_day.py
```

## Limits

- Without Docker, the separate process is not a security sandbox. The submission runs as you, so it can read or change whatever you can, the grader included.
- The hidden checks are public here to show how they are built, so this task can no longer test anyone. In real use, only the `task` folder leaves your hands.
- The random accounts stay within 14 billing periods, prices up to 200.00 and start dates from 2024 to 2028. A rare mistake can still pass, above all one that shows only outside that range.
- The grader judges the invoices. It says nothing about readability, or about speed beyond the 30 seconds for the whole run.
- The wrong solutions were written for this repository, one mistake at a time. They were not collected from real solvers.

## Files

- `task/`: what the solver receives
- `grader/`: the reference solution, the hidden checks and the code that runs a submission
- `solutions/`: the second correct solution and the wrong ones

## License

MIT
