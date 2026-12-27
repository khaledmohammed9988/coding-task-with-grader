"""The instructions, the examples and the hidden checks agree with one another."""
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from grader.cases import HAND_WRITTEN, visible_examples
from grader.random_accounts import random_accounts

ROOT = Path(__file__).resolve().parents[1]
INSTRUCTIONS = (ROOT / "task" / "README.md").read_text(encoding="utf-8")
CASES = [case for check in (visible_examples(), *HAND_WRITTEN) for case in check.cases]


class InstructionTests(unittest.TestCase):
    def test_every_check_quotes_a_rule_word_for_word(self):
        for check in HAND_WRITTEN:
            with self.subTest(check.name):
                self.assertIn(check.rule, INSTRUCTIONS)

    def test_the_invoice_in_the_instructions_is_the_answer_to_an_example(self):
        shown = json.loads(re.search(r"```json\n(.*?)```", INSTRUCTIONS, re.DOTALL)[1])
        self.assertIn(shown, [case.invoice for case in visible_examples().cases])


class CaseTests(unittest.TestCase):
    def test_hand_written_invoices_add_up(self):
        """Guards against typing mistakes in the expected answers, without asking the reference."""
        for case in CASES:
            with self.subTest(case.title):
                invoice = case.invoice
                begin, end = (date.fromisoformat(invoice[key]) for key in ("billing_date", "next_billing_date"))
                self.assertEqual(sum(line["days"] for line in invoice["lines"]), (end - begin).days)
                self.assertEqual(sum(line["amount_cents"] for line in invoice["lines"]), invoice["total_cents"])

    def test_only_month_length_leaves_periods_of_30_days(self):
        """This keeps the checks apart: a solution that gets month lengths wrong fails one check and not all of them."""
        for check in (visible_examples(), *HAND_WRITTEN):
            for case in check.cases:
                with self.subTest(case.title):
                    days = sum(line["days"] for line in case.invoice["lines"])
                    self.assertEqual(days != 30, check.name == "month_length")

    def test_random_accounts_keep_the_promises_of_the_instructions(self):
        accounts = random_accounts(1, 300)
        self.assertEqual(accounts, random_accounts(1, 300))
        for account in accounts:
            times = [change["at"] for change in account["changes"]]
            self.assertEqual(len(set(times)), len(times))
            self.assertLessEqual({change["plan"] for change in account["changes"]}, account["prices_cents"].keys())
        self.assertTrue(any(times != sorted(times) for times in ([change["at"] for change in account["changes"]] for account in accounts)))

    def test_no_random_change_is_earlier_than_the_first_day(self):
        for account in random_accounts(2, 300):
            for change in account["changes"]:
                local = datetime.strptime(change["at"], "%Y-%m-%dT%H:%M:%SZ") + timedelta(minutes=account["utc_offset_minutes"])
                self.assertGreaterEqual(local.date().isoformat(), account["start_date"])


class StarterTests(unittest.TestCase):
    def test_the_examples_script(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(shutil.copytree(ROOT / "task", Path(name) / "task"))
            shutil.copyfile(ROOT / "grader" / "reference.py", folder / "solution.py")
            output = subprocess.run([sys.executable, "-B", folder / "try_examples.py"], capture_output=True, text=True, encoding="utf-8").stdout
        self.assertEqual(re.findall(r"^\w+", output, re.MULTILINE), ["ok", "ok", "ok"])


if __name__ == "__main__":
    unittest.main()
