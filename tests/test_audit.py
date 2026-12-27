"""The grader accepts the correct solutions and rejects each wrong one for the reason that the solution states."""
from difflib import unified_diff
from pathlib import Path
import re
import unittest

from grader.audit import CORRECT, NAMES, ROOT, run_audit, table


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.correct, cls.wrong = run_audit()

    def test_correct_solutions_pass_every_check(self):
        for item in self.correct:
            with self.subTest(item.path.name):
                self.assertTrue(item.passed, item)

    def test_wrong_solutions_pass_the_examples_and_fail_as_stated(self):
        self.assertEqual(len(self.wrong), 13)
        for item in self.wrong:
            with self.subTest(item.path.name):
                self.assertTrue(item.examples_passed)
                self.assertEqual(item.failed, item.expected)
                self.assertGreater(item.random_failed, 0)

    def test_every_hand_written_check_is_needed(self):
        """For each check there is a wrong solution that no other hand-written check catches."""
        self.assertEqual([item.failed for item in self.wrong if len(item.failed) == 1], [[name] for name in NAMES])

    def test_readme_shows_the_table(self):
        self.assertIn(f"\n{table(self.wrong)}\n", (ROOT / "README.md").read_text(encoding="utf-8"))


class WrongSolutionTests(unittest.TestCase):
    def test_a_wrong_solution_is_the_reference_with_one_mistake(self):
        def code(path: Path) -> list[str]:
            return re.sub(r'\A""".*?"""\n', "", path.read_text(encoding="utf-8"), flags=re.DOTALL).splitlines()

        for path in sorted((ROOT / "solutions" / "wrong").glob("*.py")):
            if path.stem == "memorised_examples":
                continue
            added = [line for line in unified_diff(code(CORRECT[0]), code(path), n=0, lineterm="") if re.match(r"\+(?!\+)", line)]
            with self.subTest(path.name):
                self.assertTrue(0 < len(added) <= 7, added)


if __name__ == "__main__":
    unittest.main()
