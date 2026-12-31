"""Unit tests and golden-set regression checks (standard library only)."""
import json
from pathlib import Path
import unittest
from evaluation.guardrails import DEFAULT_MAX_INPUT_CHARS, check_input

GOLDEN_SET = Path(__file__).with_name("golden_set.jsonl")

class GuardrailTests(unittest.TestCase):
    def test_golden_set(self):
        cases = [json.loads(line) for line in GOLDEN_SET.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreaterEqual(len(cases), 8, "Golden set unexpectedly small")
        for case in cases:
            with self.subTest(case=case["id"]):
                result = check_input(case["input"])
                self.assertEqual(result.allowed, case["expected_allowed"])
                self.assertEqual(result.category, case["expected_category"])

    def test_exact_limit_is_allowed(self):
        self.assertTrue(check_input("a" * DEFAULT_MAX_INPUT_CHARS).allowed)

    def test_one_character_over_limit_is_blocked(self):
        result = check_input("a" * (DEFAULT_MAX_INPUT_CHARS + 1))
        self.assertFalse(result.allowed)
        self.assertEqual(result.category, "length")

    def test_non_text_is_blocked(self):
        result = check_input(None)  # type: ignore[arg-type]
        self.assertFalse(result.allowed)
        self.assertEqual(result.category, "invalid_input")

    def test_custom_limit(self):
        self.assertTrue(check_input("four", max_chars=4).allowed)
        self.assertEqual(check_input("five!", max_chars=4).category, "length")

if __name__ == "__main__":
    unittest.main()
