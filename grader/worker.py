"""Runs inside the submission's own process.

It receives accounts and nothing else: no expected answer and no name of a check. It writes one line of
JSON for each account, so the grader can tell which one a crash or an endless loop belongs to.
"""
import importlib.util
import json
import os
import sys


def main() -> None:
    accounts = json.load(sys.stdin)
    # The answers leave through a private copy of standard output. What the submission prints goes nowhere.
    channel = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)

    def send(kind: str, value: object) -> None:
        channel.write(json.dumps({kind: value}, allow_nan=False) + "\n")
        channel.flush()

    def explain(error: BaseException) -> str:
        return f"{type(error).__name__}: {error}"[:300]

    try:
        spec = importlib.util.spec_from_file_location("solution", "solution.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules["solution"] = module
        spec.loader.exec_module(module)
        function = module.invoice
    except BaseException as error:
        for _ in accounts:
            send("problem", f"the file could not be loaded: {explain(error)}")
        return
    for account in accounts:
        try:
            send("answer", function(account))
        except BaseException as error:
            send("problem", explain(error))


if __name__ == "__main__":
    main()
    sys.stderr.flush()
    os._exit(0)  # a thread that the submission left running must not keep the process alive
