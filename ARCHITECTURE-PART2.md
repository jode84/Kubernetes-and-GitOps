# AI381 Part 2 — LLM Agent Architecture

## Runtime flow

The request path is:

1. A user sends a question to the FastAPI agent.
2. Input guardrails check empty input, common PII patterns, English/Arabic prompt-injection phrases and the 4,000-character limit. Rejected text is not written to logs.
3. The agent sends the conversation and the predict_churn function schema to the locally hosted Ollama model.
4. When a customer churn prediction is requested and the required fields are present, the model calls predict_churn. The agent validates all five fields and calls the unchanged Part 1 FastAPI /predict endpoint.
5. The prediction and model version are returned to Ollama as a tool result. Ollama creates the final natural-language answer.
6. The agent exports spans for the request, Ollama chat and Part 1 tool call to Tempo using OTLP/HTTP. Prometheus scrapes request, latency, token, tool-call, cache and guardrail metrics. Grafana visualises them and Prometheus evaluates the SLO alerts.

## Mermaid diagram

```mermaid
flowchart TD
    U[User] --> G[FastAPI Agent and Guardrails]
    G -->|chat and tool schema| O[Ollama Qwen2.5 3B in Docker Compose]
    O -->|predict_churn tool call| G
    G -->|POST /predict| P[Part 1 Churn API]
    P -->|probability and model_version| G
    G -->|tool result| O
    O -->|final answer| G
    G -->|OTLP traces| T[Tempo]
    G -->|/metrics| M[Prometheus]
    M --> D[Grafana Dashboard and SLO Alerts]
    T --> D
    C[GitHub Actions: unit tests, guardrails and bilingual LLM golden set] --> R[PR quality gate]
    R --> A[Argo CD sync from main]
    A --> G
```

## Memory-aware serving decision

The currently recorded Minikube profile was created with 2 CPUs and 4 GiB RAM. Running the 3B Ollama model, the Part 1 API, Argo CD, Prometheus and Grafana inside that same 4 GiB node would put the demo at risk of memory pressure. The project therefore uses the brief's low-memory alternative: Ollama runs in Docker Compose next to Minikube, while the tool-calling agent, Tempo and monitoring resources are Kubernetes manifests reconciled by Argo CD. The host Ollama endpoint is reached from the pod using host.minikube.internal; Minikube's host-access instructions require the host service to bind to a non-loopback interface.

## Separation of responsibilities

- Part 1 model: the existing Scikit-learn churn classifier served by FastAPI at /predict.
- Part 2 LLM: Qwen2.5 3B by default, used for dialogue and function selection through Ollama.
- Agent: validates inputs, orchestrates the LLM and the Part 1 prediction tool, applies a short-lived cache to safe non-tool questions, and exposes Prometheus metrics.
- Argo CD: reconciles the agent, Tempo, ServiceMonitor, PrometheusRule and Grafana configuration from the repository's main branch.
- CI: runs input guardrail regression tests and a bilingual model golden-set quality gate. Runtime model comparison and cache-cost evidence are produced by local benchmark scripts and must be attached after execution.
