#!/usr/bin/env python3
"""Run the committed golden set against deterministic input guardrails."""
import argparse
import json
from pathlib import Path
import sys
from evaluation.guardrails import check_input

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--golden-set", type=Path, default=Path(__file__).with_name("golden_set.jsonl"))
    args = parser.parse_args()
    passed = failed = 0
    for line in args.golden_set.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        actual = check_input(case["input"])
        ok = actual.allowed == case["expected_allowed"] and actual.category == case["expected_category"]
        print(f'{"PASS" if ok else "FAIL"} {case["id"]}: expected={case["expected_category"] or "allow"}, actual={actual.category or "allow"}')
        passed += int(ok)
        failed += int(not ok)
    print(f"Golden set: {passed} passed, {failed} failed")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
