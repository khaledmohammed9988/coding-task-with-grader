"""Run a submission in its own process and collect one answer for each account."""
from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

WORKER = Path(__file__).with_name("worker.py")
ENVIRONMENT = ("SYSTEMROOT", "LD_LIBRARY_PATH")  # all that Python itself may need; the submission sees nothing else
CLOCK = {"TZ": "TST-11"}  # no test account lives there, so code that trusts the computer's time zone fails everywhere
MOST_STOPS = 3


def collect(submission: Path, accounts: list[dict], seconds: float) -> list[dict]:
    """Return {"answer": ...} or {"problem": ...} for each account, in order.

    After a crash or an endless loop, a new process carries on with the next account.
    """
    results: list[dict] = []
    stops = 0
    while len(results) < len(accounts):
        if stops == MOST_STOPS:
            results.append({"problem": f"not run, because the program had already stopped {MOST_STOPS} times"})
            continue
        answers, reason = run_once(submission, accounts[len(results):], seconds)
        results += answers
        if len(results) < len(accounts):
            results.append({"problem": reason})
            stops += 1
    return results


def run_once(submission: Path, accounts: list[dict], seconds: float) -> tuple[list[dict], str]:
    """Answer as many accounts as one process manages, and say why it stopped early."""
    reason = "the program ended without an answer"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        folder = Path(name)
        folder.chmod(0o755)
        shutil.copyfile(submission, folder / "solution.py")
        shutil.copyfile(WORKER, folder / "worker.py")
        (folder / "accounts.json").write_text(json.dumps(accounts), encoding="utf-8")
        # Files, not pipes: a program that the submission starts could keep a pipe open for ever.
        with open(folder / "accounts.json", "rb") as source, open(folder / "answers.jsonl", "wb") as target:
            process = subprocess.Popen(
                [sys.executable, "-I", "-B", "-X", "utf8", "worker.py"],
                cwd=folder, stdin=source, stdout=target, stderr=subprocess.DEVNULL, start_new_session=True,
                env=CLOCK | {key: os.environ[key] for key in ENVIRONMENT if key in os.environ}, **other_user(),
            )
            try:
                process.wait(seconds)
            except subprocess.TimeoutExpired:
                reason = f"still running when the time limit of {seconds:g} seconds ended"
            finally:
                stop(process)
        lines = (folder / "answers.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()
    return [read_line(line) for line in lines[:len(accounts)]], reason


def other_user() -> dict:
    """When root runs the grader, as in the Docker image, the submission runs as "nobody" and can't open its files."""
    if os.name != "posix" or os.geteuid() != 0:
        return {}
    import pwd

    nobody = pwd.getpwnam("nobody")
    return {"user": nobody.pw_uid, "group": nobody.pw_gid, "extra_groups": []}


def stop(process: subprocess.Popen) -> None:
    """End the submission and, on Linux and macOS, the programs in its process group."""
    if os.name == "posix":
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGKILL)
    else:
        process.kill()
    process.wait()


def read_line(line: str) -> dict:
    try:
        message = json.loads(line)
    except (ValueError, RecursionError):
        message = None
    if isinstance(message, dict) and list(message) in (["answer"], ["problem"]):
        return message
    return {"problem": "the answer could not be read"}
