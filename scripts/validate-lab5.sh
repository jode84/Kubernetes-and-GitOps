#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> Checking required Lab 5 deliverables"
required=(
  "deploy/base/namespace.yaml"
  "deploy/base/deployment.yaml"
  "deploy/base/service.yaml"
  "deploy/base/hpa.yaml"
  "deploy/base/gateway.yaml"
  "deploy/base/servicemonitor.yaml"
  "deploy/base/slo-rules.yaml"
  "deploy/base/kustomization.yaml"
  "deploy/platform/gatewayclass.yaml"
  "deploy/argocd/application.yaml"
  "monitoring/values.yaml"
  "monitoring/dashboard.json"
  "monitoring/slo-rules.yaml"
  "loadtest/k6.js"
  "drift/drift_report.py"
  "COST.md"
)
for file in "${required[@]}"; do
  test -s "$file" || { echo "Missing or empty required file: $file" >&2; exit 1; }
done

echo "==> Rendering Kubernetes manifests with Kustomize"
kubectl kustomize deploy/base > /tmp/lab5-rendered.yaml
grep -q 'kind: Deployment' /tmp/lab5-rendered.yaml
grep -q 'kind: HorizontalPodAutoscaler' /tmp/lab5-rendered.yaml
grep -q 'kind: ServiceMonitor' /tmp/lab5-rendered.yaml
grep -q 'kind: PrometheusRule' /tmp/lab5-rendered.yaml
grep -q 'ChurnApiAvailabilitySLOBreach' /tmp/lab5-rendered.yaml
grep -q 'ChurnApiLatencySLOBreach' /tmp/lab5-rendered.yaml

echo "==> Validating Grafana dashboard JSON and four required panels"
python - <<'PY'
import json
from pathlib import Path

dashboard = json.loads(Path("monitoring/dashboard.json").read_text(encoding="utf-8"))
panels = dashboard.get("panels", [])
expected = {
    "Requests per second",
    "p95 latency (seconds)",
    "Error rate",
    "Prediction distribution",
}
actual = {panel.get("title") for panel in panels}
if len(panels) != 4 or actual != expected:
    raise SystemExit(f"Dashboard must contain exactly the four Lab 5 panels. Found: {sorted(actual)}")
for panel in panels:
    targets = panel.get("targets", [])
    if not targets or not targets[0].get("expr"):
        raise SystemExit(f"Panel has no Prometheus query: {panel.get('title')}")
print("Dashboard JSON is valid and all four panels have PromQL queries.")
PY

echo "==> Checking SLO alerts and load-test thresholds"
grep -q 'ChurnApiAvailabilitySLOBreach' monitoring/slo-rules.yaml
grep -q 'ChurnApiLatencySLOBreach' monitoring/slo-rules.yaml
grep -q 'http_req_failed' loadtest/k6.js
grep -q 'http_req_duration' loadtest/k6.js

echo "==> Checking that Kustomize points to a real GHCR image, not a placeholder"
grep -Eq 'newName: ghcr.io/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+' deploy/base/kustomization.yaml
grep -Eq 'newTag: "[A-Fa-f0-9]{7,40}"' deploy/base/kustomization.yaml

echo "Lab 5 static validation passed."
