# Evaluation and guardrails

This directory implements the Lab 5 Part 2 baseline without adding dependencies to the existing churn API or Kubernetes manifests.

## What is included

- guardrails.py: deterministic checks for empty/non-text input, common PII patterns, English/Arabic prompt-injection phrases, and a configurable character limit.
- golden_set.jsonl: regression examples covering safe English/Arabic prompts and blocked categories.
- test_guardrails.py: Python unittest tests, including every golden-set case.
- run_golden_set.py: readable command-line golden-set report.
- MODEL-COMPARISON.md: a sourced desk comparison of two candidate local models. Runtime metrics are clearly marked not measured.

## Run locally

From the repository root (Python 3.10+):

    python -m unittest -v evaluation.test_guardrails
    python -m evaluation.run_golden_set

No third-party Python packages are required.

## Integrate into an agent

Call check_input(user_text) before forwarding untrusted text to the LLM. If result.allowed is false, return a safe validation response and do not call the model. Do not log the raw rejected text; log only the reason/category and a request correlation ID. Keep the default limit at 4,000 characters unless the product requirement defines another value.

These regex checks are a baseline, not comprehensive PII detection or a complete prompt-injection defense. For production, add locale-aware PII detection, contextual injection testing, output validation, rate limiting, and human escalation where appropriate.

## CI behavior

The dedicated GitHub Actions workflow runs the tests and golden set on pushes and pull requests. It does not need Minikube, Ollama, credentials, or access to a live /predict endpoint. The existing Lab 3 /predict API is a churn prediction service; it is not treated as an LLM endpoint and is not falsely used as a model-quality benchmark here.

## Remaining runtime work

Run the model comparison on the actual Ollama/Minikube environment and fill in the measurement table in MODEL-COMPARISON.md. No latency, Arabic quality, throughput, or cost numbers are fabricated by CI.
