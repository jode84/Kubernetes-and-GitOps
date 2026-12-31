# LLM model-selection memo — Part 2

## Purpose and current selection

The brief asks the group to use the model chosen for the laptop in Lab 6. This repository uses qwen2.5:3b as the documented default because it is the example in the Part 2 brief. Before the final demo, check the exact output of the group's choose_model.py; if it selected another tag, update OLLAMA_MODEL in deploy/part2/agent-config.yaml, pull that tag in Compose, and update the CI workflow model variable.

The agent invokes the Part 1 churn API at /predict as a tool. The language model is not represented as the Part 1 prediction model.

## Candidates

| Criterion | Qwen2.5 3B | Llama 3.2 3B |
|---|---|---|
| Ollama tag | qwen2.5:3b | llama3.2:3b |
| Approximate download size | 1.9 GB | 2.0 GB |
| Quality on this project golden set | Not measured until the local benchmark runs | Not measured until the local benchmark runs |
| Arabic ability | Model card lists Arabic among more than 29 supported languages; project-specific Arabic score must be measured | Model card lists eight officially supported languages; Arabic is not in that list, although broader multilingual training is described |
| Latency / throughput | Measure median and p95 on the same laptop | Measure median and p95 on the same laptop |
| Cost | Local compute/electricity; no hosted token price in this setup | Local compute/electricity; no hosted token price in this setup |
| License | Qwen Research License Agreement for the 3B tag; review the exact terms | Meta Llama 3.2 Community License; review the exact terms |
| Data residency | With local Ollama and no external inference proxy, prompts remain in the local deployment path; verify logs, telemetry and egress | Same deployment condition; model choice alone does not guarantee residency |

## Reproducible measurement protocol

1. Use the same laptop, Ollama version, context/generation settings and bilingual golden set for both candidates.
2. Pull the exact tags: qwen2.5:3b and llama3.2:3b.
3. Run at least two warm-up requests and then at least 10 measured rounds per prompt/model.
4. Record overall and Arabic pass rate, median latency, p95 latency, prompt/completion token counts and model memory.
5. Generate evidence with:

   python -m evaluation.benchmark_models --models qwen2.5:3b,llama3.2:3b --rounds 10

6. Attach evaluation/model-benchmark-results.json and explain any different winner from the provisional choice.

## Decision

Qwen2.5 3B is the provisional candidate because Arabic is explicitly listed among its supported languages and the 3B model is a practical local size. This is not a claim that it wins measured quality or speed: those values remain unmeasured until the local script is run. If Lab 6 selected a different model for this laptop, that Lab 6 selection takes precedence and this memo must be updated with the measured candidate pair.

## Primary model references

- [Qwen2.5 3B Instruct official model card and license](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct)
- [Qwen2.5 official release and per-size license table](https://qwenlm.github.io/blog/qwen2.5-llm/)
- [Ollama Qwen2.5 3B tag, quantization and download size](https://ollama.com/library/qwen2.5:3b)
- [Meta Llama 3.2 3B Instruct official model card, supported languages and license](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct)
- [Ollama Llama 3.2 model page](https://ollama.com/library/llama3.2)
