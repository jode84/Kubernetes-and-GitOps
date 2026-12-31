# Individual video script — AI381 Project Part 2

**Target length:** 6–8 minutes. Record alone, with your face and voice visible and the project repository/runtime on screen. Replace every bracketed item with your actual details and actual local output. Do not read or show unmeasured values as if they were measured.

## Opening — about 30 seconds

Show your e-learning profile page with your name and student ID visible.

Suggested wording:

> Hello, my name is [your name], my student ID is [your ID], and I am a member of Group 23. This is my individual demonstration for AI381 Project Part 2. I will show the LLM agent integration, how it uses our Part 1 churn model as a tool, and how we evaluate and monitor it.

## Part 1 — the component and code — about 3 minutes

Open the group repository at https://github.com/jode84/Kubernetes-and-GitOps and show the Part 2 pull request and the relevant files.

Suggested wording:

> The Part 2 implementation adds a tool-calling LLM agent. Ollama serves the local Qwen2.5 3B model by default, while the agent is a FastAPI service. The agent does not replace our Part 1 churn model. It calls the existing Part 1 `/predict` endpoint through a validated `predict_churn` tool.

Show these files:
- `agent/main.py`: the Ollama chat call, the tool schema, the Part 1 prediction function, input guardrails, cache and metrics.
- `evaluation/guardrails.py`: the baseline checks for common PII patterns, prompt-injection phrases, empty input and the input-length limit.
- `evaluation/agent_golden_set.jsonl` and `evaluation/run_agent_golden_set.py`: the bilingual response-quality test.
- `.github/workflows/evaluation-guardrails.yml`: the CI steps and the minimum quality gate.
- `agent/tracing.py`: OpenTelemetry export to Tempo.

Suggested design-choice explanation:

> The current Minikube profile has 2 CPUs and 4 GiB of memory. To avoid putting the model inside that small Kubernetes node, the project uses the low-memory option allowed by the brief: Ollama runs in Docker Compose beside Minikube. The agent and observability services remain in Kubernetes and are reconciled by Argo CD.

Show the actual PR checks. State the actual conclusion and the exact commit/PR you are showing. Do not say that local runtime deployment passed until you have run it on the laptop.

## Part 2 — how it fits into the system — about 2 minutes

Open `ARCHITECTURE-PART2.md` and point to the Mermaid architecture diagram.

Suggested wording:

> A user request first reaches the FastAPI agent. Guardrails check the input before it is sent to the LLM. Ollama decides whether to answer directly or call `predict_churn`. When a churn prediction is needed, the agent validates the five customer fields and calls the existing Part 1 `/predict` service. The prediction and model version are returned to Ollama, which produces the final answer.

Name the other components:
- Part 1 FastAPI service: returns churn probability and model version.
- Ollama: serves the conversational LLM locally.
- Argo CD: syncs the agent and observability manifests from the repository.
- Prometheus and Grafana: collect and display request rate, latency, errors, tokens, tool calls, cache hits and drift signals.
- Tempo: stores OpenTelemetry traces for the agent, LLM calls and Part 1 tool calls.
- GitHub Actions: runs the unit tests, guardrail golden set, bilingual LLM golden set, manifest render and container build.

Show one real request and its output:

- Request: [paste the exact request you ran].
- `tool_called`: [actual value].
- Part 1 `churn_probability`: [actual value].
- Part 1 `model_version`: [actual value].
- `trace_id`: [actual value].

Then open the corresponding trace in Tempo and show the `agent.request`, `llm.ollama.chat` and `tool.part1.predict` spans.

## Part 3 — reflection — about 2 minutes

Use real events from your own run. Suggested structure:

> One design decision was to run Ollama beside Minikube in Docker Compose because the local Kubernetes node is limited to 2 CPUs and 4 GiB of memory. The trade-off is that the model endpoint is outside the Kubernetes cluster, so the host connection and local firewall must be configured safely.

> One issue we anticipated was the difference between a successful CI test and a successful laptop deployment. CI can validate code and build the image, but it cannot prove that the local Ollama service, Part 1 API, Argo CD, Prometheus, Grafana and Tempo are all running together on the laptop. We therefore added an explicit local runbook and runtime checks.

> The cache is another trade-off: it reduces repeated LLM calls for safe non-tool questions, but it is in-memory and expires after the configured TTL. We measure its effect instead of assuming a cost saving.

Finish with what you personally learned:

> I learned how an LLM agent can use an existing machine-learning API as a tool, and how guardrails, CI evaluation, traces, metrics and GitOps fit together. I also learned that a passing test is not the same as a verified deployment; runtime evidence and honest measurements are essential.

## Final recording checklist

- [ ] Face and voice are visible/audible throughout.
- [ ] E-learning profile with name and student ID is shown at the start.
- [ ] Group repository, your relevant PR/commits and code are shown.
- [ ] Architecture diagram and one request flow are explained.
- [ ] A real request, real Part 1 prediction result and real trace are shown.
- [ ] Real local benchmark results are shown, or clearly identified as still pending.
- [ ] Video is 6–8 minutes, named according to the assignment, uploaded in the correct Teams assignment, and turned in.
- [ ] The individual self-check is submitted separately.