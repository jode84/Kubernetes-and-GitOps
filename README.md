# AI381 Lab 5 — Kubernetes and GitOps

This repository contains the Kubernetes, GitOps, observability, SLO, load-test, drift and cost artifacts for AI381 Lab 5.

## Existing model service

The deployment reuses the tested Lab 3 image: `ghcr.io/jode84/mlops-churn-api:781b697`. The source repository `jode84/mlops-project-1` is intentionally read-only for this lab; no changes are made there.

> Before deploying, verify that the GHCR package is public and that tag `781b697` is available. If not, update `deploy/base/kustomization.yaml` to a verified successful Lab 3 image tag.

## Repository layout

- `deploy/base/`: namespace, deployment, service, HPA, Gateway API, ServiceMonitor and Kustomize.
- `deploy/platform/`: cluster-scoped GatewayClass.
- `deploy/argocd/`: Argo CD application targeting this repository's `main` branch.
- `monitoring/`: slim kube-prometheus-stack values, Grafana dashboard and SLO alert rules.
- `loadtest/`: k6 load test.
- `drift/`: Evidently drift-report generator.
- `COST.md`: AKS versus Azure Container Apps cost estimate.

## Platform setup (WSL2 Ubuntu)

Start Docker Desktop first, then run:

```bash
minikube start --driver=docker --cpus=4 --memory=6g --addons=metrics-server
kubectl get nodes
helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm --version v1.9.2 -n envoy-gateway-system --create-namespace --wait
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack -n monitoring --create-namespace -f monitoring/values.yaml --wait
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.5.4/manifests/install.yaml
kubectl -n argocd rollout status deploy/argocd-server --timeout=300s
```

Install the GatewayClass and app:

```bash
kubectl apply -f deploy/platform/gatewayclass.yaml
kubectl apply -k deploy/base
kubectl apply -f deploy/argocd/application.yaml
kubectl -n argocd get applications
kubectl -n churn get pods
```

The GHCR image must be public for an unauthenticated Minikube pull. If pods show `ImagePullBackOff`, verify package visibility and the image tag before changing anything else.

## Access the API

```bash
kubectl -n churn port-forward svc/churn-api 8080:80
```

In another terminal:

```bash
curl -fsS http://localhost:8080/health
curl -fsS http://localhost:8080/metrics
```

Example prediction:

```bash
curl -fsS -X POST http://localhost:8080/predict -H 'Content-Type: application/json' -d @sample_request.json
```

## GitOps image updates

The workflow `.github/workflows/gitops-bump.yml` polls the latest successful CI run in the public Lab 3 source repository and updates the Kustomize image tag in this repository. Run it manually from Actions for an immediate check, or allow the scheduled check to run. This avoids pretending that a workflow in this repository can receive a `workflow_run` event from a different repository.

## Monitoring and evidence

- Grafana: `kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80`
- Prometheus: `kubectl -n monitoring port-forward svc/monitoring-kube-prometheus-prometheus 9090:9090`
- SLO rules: `kubectl apply -f monitoring/slo-rules.yaml`
- Load test: `docker run --rm -i -e URL=http://host.docker.internal:8080 grafana/k6 run - < loadtest/k6.js`
- HPA: `kubectl get hpa -n churn -w`
- Drift report: `pip install -r drift/requirements.txt && python drift/drift_report.py`

The drift workflow (`.github/workflows/generate-drift-report.yml`) installs the pinned-range dependencies, downloads the public Lab 3 reference dataset at runtime, generates `reports/drift_report.html`, and commits the generated artifact to this Lab 5 repository. Run it manually from GitHub Actions when you need to refresh the report, or push a change under `drift/`. It never modifies the source Lab 3 repository.

## Windows PowerShell runbook

For the step-by-step Windows PowerShell commands, API timeout isolation, monitoring, load test, drift report generation, and controlled rollback demo, see [RUNBOOK-LAB5.md](RUNBOOK-LAB5.md).

Run the read-only local preflight collector with `powershell -ExecutionPolicy Bypass -File .\\scripts\\verify-lab5.ps1`.

## Important

Creating the repository and committing manifests does not mean Minikube, Argo CD, Grafana, load tests or the drift report have been run. Those runtime demonstrations must be performed on the laptop and shown in the Lab 5 video.


## Final submission checklist

Use [SUBMISSION-CHECKLIST-LAB5.md](SUBMISSION-CHECKLIST-LAB5.md) for the final runtime evidence, cost validation, video and Teams submission checks.


## AI381 Project Part 2 — LLM and Agent Extension

See [README-PART2.md](README-PART2.md) for the Part 2 architecture, Compose justification, CI/evaluation details and deployment overview. Follow [DEMO-RUNBOOK-PART2.md](DEMO-RUNBOOK-PART2.md) for exact local commands. The Ollama service runs in Docker Compose next to Minikube because the current local Minikube profile has 2 CPUs and 4 GiB RAM; this is the low-memory option allowed by the Part 2 brief.
