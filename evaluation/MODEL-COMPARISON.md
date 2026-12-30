# Model comparison memo — candidates for the Lab 5 agent

**Status:** desk comparison only. No model was benchmarked in this repository, so latency, quality scores, token throughput, and measured cost are intentionally marked **not measured**. Complete the benchmark table on the target Minikube hardware before making a deployment decision.

## Candidate models

| Criterion | Llama 3.1 8B Instruct | Qwen2.5 7B Instruct |
|---|---|---|
| Model card | [Meta Llama 3.1 8B](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct) | [Qwen2.5 7B](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) |
| Quality | Not measured on this project's golden set | Not measured on this project's golden set |
| Arabic | Arabic is among the supported languages listed by Meta; project-specific quality not measured | Multilingual model card includes Arabic; project-specific quality not measured |
| Latency / throughput | Not measured; depends on quantization, CPU/GPU, context and concurrency | Not measured; depends on quantization, CPU/GPU, context and concurrency |
| Cost | No hosted API price assumed. Self-hosting still consumes compute, memory, storage and electricity | No hosted API price assumed. Self-hosting still consumes compute, memory, storage and electricity |
| License | Meta Llama 3.1 Community License (custom terms; review acceptable-use and redistribution conditions) | Apache-2.0 (see model card and repository license) |
| Data residency | With Ollama running locally in the cluster and no external proxy, prompts can remain inside the cluster; verify logs, telemetry, backups and egress | Same deployment condition; model choice alone does not guarantee residency |

## Recommended evaluation protocol

1. Pin exact model tags and quantization variants in the deployment notes.
2. Run the same Arabic/English prompt set against both models on the same Minikube node, with the same context size and generation settings.
3. Record at least 30 requests per model after warm-up. Report median and p95 latency, tokens/second, failures, and peak memory.
4. Score answer quality with a documented rubric (correctness, completeness, groundedness, and Arabic fluency). Use two reviewers if possible and keep the raw anonymized scores.
5. Calculate cost per 1,000 requests from measured resource use and the actual compute/electricity or hosted-provider rate. Do not equate “no API bill” with zero cost.
6. Record the exact model revision, quantization, runtime version, hardware, date, and data-flow configuration.

## Measurement record (fill after running)

| Metric | Llama 3.1 8B Instruct | Qwen2.5 7B Instruct |
|---|---:|---:|
| Quality score (rubric / 5) | Not measured | Not measured |
| Arabic score (rubric / 5) | Not measured | Not measured |
| Median latency (ms) | Not measured | Not measured |
| p95 latency (ms) | Not measured | Not measured |
| Throughput (tokens/s) | Not measured | Not measured |
| Cost / 1,000 requests | Not measured | Not measured |
| Peak memory (MiB) | Not measured | Not measured |

## Provisional conclusion

Both are plausible self-hosted candidates. Qwen2.5 7B has the simpler Apache-2.0 licensing position; Llama 3.1 8B has a separate community license that needs review. **Do not select a winner on quality, Arabic performance, or speed until the same on-cluster benchmark has been run.** If strict data residency is required, validate network egress and telemetry for the whole deployment, not just the model runtime.

## Primary references

- [Meta Llama 3.1 model card and license](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct)
- [Qwen2.5 7B model card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)
- [Ollama documentation](https://ollama.com/)
