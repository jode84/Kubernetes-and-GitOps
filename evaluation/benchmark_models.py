"""Compare two local Ollama models on the same bilingual golden set."""
import argparse
import json
import os
from pathlib import Path
import statistics
import time

import requests

from agent.main import SYSTEM_PROMPT


def p95(values):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int(0.95 * len(ordered) + 0.999) - 1))]


def evaluate(model, cases, base_url, rounds):
    rows = []
    for round_no in range(rounds):
        for case in cases:
            start = time.perf_counter()
            response = requests.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT + " Answer in at most two sentences."},
                        {"role": "user", "content": case["question"]},
                    ],
                    "stream": False,
                    "options": {"temperature": 0, "num_predict": 160},
                },
                timeout=(5, 300),
            )
            response.raise_for_status()
            data = response.json()
            answer = (data.get("message") or {}).get("content", "")
            latency = time.perf_counter() - start
            matches = [word for word in case["expected_any"] if word.casefold() in answer.casefold()]
            rows.append({
                "case": case["id"], "language": case["language"],
                "pass": len(matches) >= int(case.get("min_matches", 1)),
                "matched_keywords": matches, "latency_seconds": latency,
                "prompt_tokens": int(data.get("prompt_eval_count") or 0),
                "completion_tokens": int(data.get("eval_count") or 0),
            })
            print(f"{model} round {round_no + 1} {case['id']}: {latency:.2f}s, pass={rows[-1]['pass']}")
    latencies = [row["latency_seconds"] for row in rows]
    arabic = [row for row in rows if row["language"] == "ar"]
    return {
        "model": model,
        "cases": len(rows),
        "overall_pass_rate": sum(row["pass"] for row in rows) / max(1, len(rows)),
        "arabic_pass_rate": sum(row["pass"] for row in arabic) / max(1, len(arabic)),
        "median_latency_seconds": statistics.median(latencies),
        "p95_latency_seconds": p95(latencies),
        "prompt_tokens": sum(row["prompt_tokens"] for row in rows),
        "completion_tokens": sum(row["completion_tokens"] for row in rows),
        "runs": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default="qwen2.5:3b,llama3.2:3b")
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--output", type=Path, default=Path("evaluation/model-benchmark-results.json"))
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be at least 1")
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    cases = [json.loads(line) for line in Path(__file__).with_name("agent_golden_set.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    results = [evaluate(model.strip(), cases, base_url, args.rounds) for model in args.models.split(",") if model.strip()]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": results}, indent=2), encoding="utf-8")
    print(f"Saved measured results to {args.output}")


if __name__ == "__main__":
    main()
