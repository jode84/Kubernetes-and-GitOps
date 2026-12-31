"""Run a small bilingual response-quality gate against the configured Ollama model."""
import argparse
import json
import os
from pathlib import Path
import statistics
import sys
import time

import requests

from agent.main import SYSTEM_PROMPT


def percentile95(values):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int(0.95 * len(ordered) + 0.999) - 1))]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"))
    parser.add_argument("--golden-set", type=Path, default=Path(__file__).with_name("agent_golden_set.jsonl"))
    parser.add_argument("--min-pass-rate", type=float, default=0.80)
    args = parser.parse_args()
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    cases = [json.loads(line) for line in args.golden_set.read_text(encoding="utf-8").splitlines() if line.strip()]
    passed = 0
    latencies = []
    prompt_tokens = 0
    completion_tokens = 0
    for case in cases:
        started = time.perf_counter()
        response = requests.post(
            f"{base_url}/api/chat",
            json={
                "model": args.model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT + " Answer in at most two sentences."},
                    {"role": "user", "content": case["question"]},
                ],
                "stream": False,
                "options": {"temperature": 0, "num_predict": 160},
            },
            timeout=(5, 240),
        )
        response.raise_for_status()
        data = response.json()
        answer = (data.get("message") or {}).get("content", "")
        elapsed = time.perf_counter() - started
        latencies.append(elapsed)
        prompt_tokens += int(data.get("prompt_eval_count") or 0)
        completion_tokens += int(data.get("eval_count") or 0)
        normalized = answer.casefold()
        matches = [word for word in case["expected_any"] if word.casefold() in normalized]
        ok = len(matches) >= int(case.get("min_matches", 1))
        passed += int(ok)
        print(f'{"PASS" if ok else "FAIL"} {case["id"]}: matched={matches}, latency={elapsed:.2f}s')
    rate = passed / max(1, len(cases))
    print(f"Agent golden set: {passed}/{len(cases)} passed ({rate:.0%}); model={args.model}")
    print(f"Latency mean={statistics.mean(latencies):.2f}s p95={percentile95(latencies):.2f}s")
    print(f"Tokens prompt={prompt_tokens} completion={completion_tokens}")
    if rate < args.min_pass_rate:
        print(f"FAIL: required pass rate is {args.min_pass_rate:.0%}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
