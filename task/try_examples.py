"""Run solution.py on the visible examples."""
import json
from pathlib import Path

from solution import invoice

for example in json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8")):
    answer = invoice(example["account"])
    if answer == example["invoice"]:
        print(f"ok     {example['title']}")
    else:
        print(f"wrong  {example['title']}\n  expected {json.dumps(example['invoice'])}\n  received {answer}")
