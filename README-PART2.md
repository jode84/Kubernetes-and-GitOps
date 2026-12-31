# AI381 Project Part 2 — LLM and Agent Extension

The Part 2 implementation is documented in this file. The existing Part 1 churn API repository remains unchanged and is called as a tool by the new agent.

## Components

- Ollama serves the local Qwen2.5 3B model (default tag; confirm the exact Lab 6 choose_model.py result before the demo).
- The FastAPI agent calls Ollama's tool-calling API and invokes the Part 1 /predict endpoint for customer churn requests.
- The existing evaluation/guardrails.py checks PII patterns, prompt-injection phrases, empty/non-text input and a 4,000-character limit before model invocation.
- The bilingual agent golden set runs against Ollama in GitHub Actions and has a minimum pass-rate gate.
- Argo CD reconciles deploy/part2. The agent, Tempo, ServiceMonitor, SLO rules and Grafana provisioning are Kubernetes manifests.
- OpenTelemetry traces are exported to Tempo. Prometheus scrapes agent request, latency, token, tool-call, cache and guardrail metrics. Grafana displays them.
- A short-lived cache avoids repeated LLM calls for safe non-tool questions. The cache benchmark measures tokens and latency before and after.

## Why Ollama uses Docker Compose beside Minikube

The current local Minikube node was created with 2 CPUs and 4 GiB RAM. Running the language model and the full Kubernetes/monitoring stack inside the same small node risks memory pressure. The project therefore uses the low-memory option explicitly allowed in the assignment: Ollama runs in Docker Compose next to Minikube. The agent and observability resources remain GitOps-managed in Kubernetes. The Ollama service binds to all host interfaces for Minikube host access; restrict port 11434 with the Windows firewall and never expose it publicly.

## Quick start

1. Start the local Ollama service and pull the required model with docker-compose.ollama.yml.
2. Build and load the agent image into Minikube.
3. Apply deploy/argocd/llm-agent-application.yaml. Argo CD syncs deploy/part2 from main.
4. Port-forward the llm-agent service and send a request containing all five Part 1 customer fields.

All exact commands, guardrail checks, Grafana/Tempo steps, benchmark commands and a fault-injection demo are in DEMO-RUNBOOK-PART2.md.

## Evaluation and evidence

Run the unit and guardrail tests locally with:

    python -m unittest -v evaluation.test_guardrails agent.test_agent
    python -m evaluation.run_golden_set

GitHub Actions also starts Ollama, pulls the configured 3B model, runs the bilingual agent golden set and builds the agent container. Model comparison and cache/FinOps measurement scripts are run against the actual local Ollama and agent endpoints. Their result JSON files are generated at runtime; no latency, quality score, cost or electricity value is fabricated in the repository.

See ARCHITECTURE-PART2.md for the system diagram and the model-selection memo at evaluation/MODEL-COMPARISON.md.
