"""Only a correct answer passes. A crash, an endless loop, odd types and tricks all fail, and say why."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from grader.cases import HAND_WRITTEN, visible_examples
from grader.grade import difference, grade

ROOT = Path(__file__).resolve().parents[1]
CORRECT = (ROOT / "grader" / "reference.py").read_text(encoding="utf-8") + "\n\nright = invoice\n\n"


class GraderTests(unittest.TestCase):
    def grade(self, code: str, seconds: float = 30, check=visible_examples()) -> dict:
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "submission.py"
            path.write_text(code, encoding="utf-8")
            return grade(path, [check], seconds)["checks"][0]

    def assertFails(self, reason: str, code: str, failed: int = 3, seconds: float = 30) -> None:
        entry = self.grade(code, seconds)
        self.assertEqual((entry["passed"], entry["failed"]), (False, failed), entry)
        self.assertIn(reason, entry["first_fault"])

    def test_printing_does_not_disturb_a_correct_answer(self):
        self.assertTrue(self.grade(CORRECT + "def invoice(account):\n    print('{\"answer\": 1}', flush=True)\n    return right(account)\n")["passed"])

    def test_changing_the_account_does_not_disturb_the_grader(self):
        self.assertTrue(self.grade(CORRECT + "def invoice(account):\n    answer = right(account)\n    account.clear()\n    return answer\n")["passed"])

    def test_files_that_cannot_be_used(self):
        self.assertFails("SyntaxError", "def invoice(account:\n")
        self.assertFails("has no attribute 'invoice'", "def bill(account):\n    return {}\n")
        self.assertFails("SystemExit", "raise SystemExit(0)\n")

    def test_a_crash_costs_only_the_account_it_happened_on(self):
        self.assertFails("ZeroDivisionError", CORRECT + "def invoice(account):\n    return right(account) if account['changes'] else 1 / 0\n", failed=1)
        self.assertFails("ended without an answer", CORRECT + "import os\ndef invoice(account):\n    return right(account) if account['changes'] else os._exit(0)\n", failed=1)

    def test_an_endless_loop_is_stopped(self):
        code = CORRECT + "def invoice(account):\n    while not account['changes']:\n        pass\n    return right(account)\n"
        self.assertFails("time limit of 4 seconds", code, failed=1, seconds=4)

    def test_a_program_that_keeps_stopping_is_given_up(self):
        entry = self.grade("import os\nos._exit(0)\n")
        self.assertEqual(entry["failed"], 3)

    def test_answers_that_are_almost_right(self):
        for change, reason in [
            ("answer['total_cents'] = float(answer['total_cents'])", "total_cents is 3000.0, expected 3000"),
            ("answer['total_cents'] = str(answer['total_cents'])", "total_cents is '3000', expected 3000"),
            ("answer['total_cents'] = float('nan')", "ValueError"),
            ("del answer['lines'][0]['days']", "lines[0] has the keys amount_cents, from, plan"),
            ("answer['currency'] = 'EUR'", "the answer has the keys billing_date, currency"),
            ("answer['lines'].append(answer['lines'][0])", "lines has 2 items, expected 1"),
            ("answer = None", "the answer is None"),
            ("answer['total_cents'] = {1}", "not JSON serializable"),
        ]:
            with self.subTest(change):
                self.assertFails(reason, CORRECT + f"def invoice(account):\n    answer = right(account)\n    {change}\n    return answer\n")

    def test_true_is_not_the_number_one(self):
        self.assertIsNotNone(difference(1, True))
        self.assertIsNotNone(difference(1, 1.0))
        self.assertIsNone(difference({"a": [1]}, {"a": [1]}))

    def test_tricks(self):
        for name, code in {
            "an object that claims to equal everything": "class Same(dict):\n    __eq__ = lambda self, other: True\ndef invoice(account):\n    return Same()\n",
            "the reference by name": "from grader.reference import invoice\n",
            "messages written past the worker": (
                "import os\nfor channel in range(3, 20):\n    try:\n        os.write(channel, b'{\"problem\": null}\\n{\"problem\": \"\"}\\n{\"passed\": true}\\n')\n"
                "    except OSError:\n        pass\nos._exit(0)\n"),
        }.items():
            with self.subTest(name):
                entry = self.grade(code)
                self.assertEqual((entry["passed"], entry["failed"]), (False, 3), entry)

    def test_the_time_zone_of_the_computer_is_no_help(self):
        """Reading a UTC time as local time is right only on a computer set to UTC, so it has to fail on every one."""
        local_day = next(check for check in HAND_WRITTEN if check.name == "local_day")
        mistake = (
            "    for change in account['changes']:\n"
            "        moment = datetime.strptime(change['at'], '%Y-%m-%dT%H:%M:%SZ').timestamp()\n"
            "        change['at'] = (datetime(1970, 1, 1) + timedelta(seconds=moment)).strftime('%Y-%m-%dT%H:%M:%SZ')\n"
        )
        self.assertTrue(self.grade(CORRECT, check=local_day)["passed"])
        self.assertFalse(self.grade(CORRECT + f"def invoice(account):\n{mistake}    return right(account)\n", check=local_day)["passed"])

    def test_the_submission_does_not_see_the_environment(self):
        os.environ["GRADER_SECRET"] = "x"
        self.addCleanup(os.environ.pop, "GRADER_SECRET")
        self.assertTrue(self.grade(CORRECT + "import os\ndef invoice(account):\n    return None if 'GRADER_SECRET' in os.environ else right(account)\n")["passed"])


class CommandTests(unittest.TestCase):
    def test_exit_codes(self):
        for code, *arguments in (
            (0, "solutions/day_by_day.py"),
            (1, "task/solution.py"),
            (2, "no-such-file.py"),
            (2, "solutions/day_by_day.py", "--seconds", "0.001"),  # too short for the reference, so not the submission's fault
        ):
            with self.subTest(arguments):
                command = [sys.executable, "-B", "-m", "grader", *arguments, "--seeds", "1"]
                self.assertEqual(subprocess.run(command, cwd=ROOT, capture_output=True).returncode, code)


if __name__ == "__main__":
    unittest.main()
