"""Unit tests for Part 2 agent contracts; external services are mocked."""
import unittest
from unittest.mock import Mock, patch

from pydantic import ValidationError

from agent.main import CustomerFeatures, call_part1_predict, cache_key, TOOLS


class AgentContractTests(unittest.TestCase):
    def test_customer_contract_matches_part1_schema(self):
        customer = CustomerFeatures.model_validate({
            "tenure_months": 5,
            "monthly_charges": 89.9,
            "contract": "month-to-month",
            "internet_service": "fiber",
            "support_calls": 3,
        })
        self.assertEqual(customer.tenure_months, 5)

    def test_invalid_customer_is_rejected_before_tool_call(self):
        with self.assertRaises(ValidationError):
            CustomerFeatures.model_validate({"tenure_months": 5})

    @patch("agent.main.requests.post")
    def test_prediction_tool_calls_real_part1_contract(self, post):
        response = Mock()
        response.json.return_value = {"churn_probability": 0.827, "model_version": "test-model"}
        post.return_value = response
        result = call_part1_predict({
            "tenure_months": 5,
            "monthly_charges": 89.9,
            "contract": "month-to-month",
            "internet_service": "fiber",
            "support_calls": 3,
        })
        self.assertEqual(result["churn_probability"], 0.827)
        post.assert_called_once()
        self.assertTrue(post.call_args.args[0].endswith("/predict"))

    def test_cache_key_is_hashed_and_case_insensitive(self):
        key = cache_key("What is Kubernetes?")
        self.assertEqual(key, cache_key(" what IS kubernetes? "))
        self.assertNotIn("Kubernetes", key)
        self.assertEqual(len(key), 64)

    def test_tool_schema_requires_all_part1_fields(self):
        required = TOOLS[0]["function"]["parameters"]["required"]
        self.assertEqual(set(required), {
            "tenure_months", "monthly_charges", "contract", "internet_service", "support_calls"
        })


if __name__ == "__main__":
    unittest.main()
