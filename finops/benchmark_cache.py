"""Measure token and latency savings from the agent's short-lived response cache."""
import json
import os
from pathlib import Path
import statistics
import time
import uuid

import requests


def run_mode(url, prompts, use_cache):
    latencies = []
    prompt_tokens = 0
    completion_tokens = 0
    hits = 0
    for prompt in prompts:
        for _ in range(2):
            started = time.perf_counter()
            response = requests.post(
                url,
                json={"message": prompt, "use_cache": use_cache},
                timeout=(5, 300),
            )
            response.raise_for_status()
            payload = response.json()
            latencies.append(time.perf_counter() - started)
            usage = payload.get("usage") or {}
            prompt_tokens += int(usage.get("prompt_tokens") or 0)
            completion_tokens += int(usage.get("completion_tokens") or 0)
            hits += int(bool(payload.get("cache_hit")))
    return {
        "requests": len(latencies),
        "mean_latency_seconds": statistics.mean(latencies),
        "p95_latency_seconds": sorted(latencies)[min(len(latencies) - 1, int(0.95 * len(latencies)))],
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "cache_hits": hits,
        "total_tokens": prompt_tokens + completion_tokens,
    }


def main():
    base_url = os.getenv("AGENT_URL", "http://127.0.0.1:8081/agent")
    prompts = json.loads(Path(__file__).with_name("cache_prompts.json").read_text(encoding="utf-8"))
    run_id = uuid.uuid4().hex[:8]
    prompts = [f"{prompt} Benchmark reference {run_id}." for prompt in prompts]
    before = run_mode(base_url, prompts, False)
    after = run_mode(base_url, prompts, True)
    savings = 1 - (after["total_tokens"] / max(1, before["total_tokens"]))
    result = {
        "run_id": run_id,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "before_cache": before,
        "after_cache": after,
        "token_savings_ratio": savings,
        "note": "Measured on the running local agent; cache entries are in-memory and expire after the configured TTL."
    }
    output = Path("finops/cache-benchmark-results.json")
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"Saved measurement to {output}")


if __name__ == "__main__":
    main()
