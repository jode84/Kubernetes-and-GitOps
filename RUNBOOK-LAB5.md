# AI381 Lab 5 — Windows PowerShell Runbook

This runbook is for the **Kubernetes-and-GitOps** repository. The original `mlops-project-1` repository is the read-only source of the model image and reference data; do not commit Lab 5 files there.

## 1. Open the correct repository

```powershell
Set-Location "$env:USERPROFILE\Kubernetes-and-GitOps"
git remote -v
git status --short --branch
```

The remote should be `https://github.com/jode84/Kubernetes-and-GitOps.git`.

For one read-only summary of Git status, Kubernetes Pods/HPA/Metrics Server, Argo CD, Gateway, monitoring objects, and Gateway `/health` + `/metrics`, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\\scripts\\verify-lab5.ps1
```

## 1A. Deep read-only diagnostics when components are unhealthy

If the summary reports Metrics API unavailable, Argo CD Degraded, Gateway not Programmed, or monitoring Pods in CrashLoopBackOff, collect the detailed causes before applying fixes:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\diagnose-lab5.ps1
```

This script only reads cluster state, events, descriptions, and logs. It does not restart, patch, apply, or delete resources. Its output identifies whether failures come from node pressure, missing Metrics Server endpoints, Gateway controller status, Argo CD health checks, or container startup errors. Share the complete output for diagnosis; redact credentials or tokens if any appear.

## 2. Confirm the deployed API

The Lab 5 cluster should already have namespace `churn`, Deployment/Service `churn-api`, HPA `churn-api`, Gateway `churn-gateway`, and Argo CD Application `churn-api`.

```powershell
kubectl get pods -n churn
kubectl get hpa -n churn
kubectl -n argocd get application churn-api
```

For a direct API test that bypasses Envoy/Gateway, open a **separate PowerShell window** and keep this command running:

```powershell
kubectl -n churn port-forward svc/churn-api 8080:80
```

In the original window, test the health, metrics, and prediction endpoints:

```powershell
curl.exe -i http://127.0.0.1:8080/health
curl.exe -i http://127.0.0.1:8080/metrics
$body = Get-Content .\sample_request.json -Raw
Invoke-RestMethod -Uri "http://127.0.0.1:8080/predict" -Method Post -ContentType "application/json" -Body $body -TimeoutSec 60
```

If direct port-forward prediction succeeds but the Gateway URL times out, investigate the Gateway/Envoy path. If both time out, inspect both API pod logs before changing timeouts or application code:

```powershell
kubectl get pods -n churn -l app=churn-api
kubectl logs -n churn -l app=churn-api --all-containers=true --since=10m --prefix
```

## 3. Monitoring, dashboard, and SLO

Check whether the monitoring release is installed:

```powershell
helm list -n monitoring
```

If it is not installed, install the lightweight chart values committed in this repository:

```powershell
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack -n monitoring --create-namespace -f monitoring/values.yaml --wait
```

Apply the SLO rules and verify that Prometheus has discovered the ServiceMonitor and rules:

```powershell
kubectl apply -f monitoring/slo-rules.yaml
kubectl get servicemonitor -n churn
kubectl get prometheusrule -n churn
```

Provision the committed dashboard automatically through the Grafana dashboard sidecar (the kube-prometheus-stack chart enables dashboard sidecar discovery by default):

```powershell
kubectl apply -f .\\monitoring\\dashboard-configmap.yaml
kubectl get configmap ai381-churn-dashboard -n monitoring
```

Then refresh Grafana Dashboards; the dashboard should appear under the AI381 folder. If the sidecar is disabled in a customized Helm release, use the manual JSON import described below.

Open Grafana in a separate terminal:

```powershell
kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
```

Browse to `http://127.0.0.1:3000`, sign in using the local credentials configured in `monitoring/values.yaml`, and import `monitoring/dashboard.json` (Dashboards → New → Import → Upload JSON file). Confirm all four panels show data after API traffic has been sent.

To inspect Prometheus rules/alerts, open another terminal and run:

```powershell
kubectl -n monitoring port-forward svc/monitoring-kube-prometheus-prometheus 9090:9090
```

Browse to `http://127.0.0.1:9090/alerts`. The current slim local values enable Alertmanager with small resource limits so the alert path is present for the demo. No external notification receiver is configured by default; show the Prometheus alert state in this local lab.

## 4. Load test and HPA evidence

Keep the API port-forward from section 2 running. In another PowerShell window, run k6 in Docker using the committed test:

```powershell
Get-Content .\loadtest\k6.js -Raw | docker run --rm -i -e URL=http://host.docker.internal:8080 grafana/k6 run -
```

While the test runs, capture HPA behavior:

```powershell
kubectl get hpa -n churn -w
```

Record the actual k6 summary and HPA replica counts. Do not claim the latency/error thresholds passed if k6 reports a failure; investigate the API latency first.

## 5. Generate the real drift report

The report is generated and committed automatically by `.github/workflows/generate-drift-report.yml`. The workflow has already generated `reports/drift_report.html` in this repository. To refresh it, open GitHub Actions → **Generate Lab 5 drift report** → **Run workflow**. A push changing files under `drift/` also triggers it.

For a local reproduction on Windows PowerShell, use a venv without needing to change the PowerShell execution policy:

```powershell
py -m venv .venv-lab5
.\\.venv-lab5\\Scripts\\python.exe -m pip install --upgrade pip
.\\.venv-lab5\\Scripts\\python.exe -m pip install -r drift\\requirements.txt
.\\.venv-lab5\\Scripts\\python.exe drift\\drift_report.py
Test-Path .\\reports\\drift_report.html
```

The local command writes the report to `reports/drift_report.html`. The GitHub Actions workflow handles committing refreshed reports automatically when run from the repository.

## 6. Demonstrate GitOps rollback (controlled lab demo)

This intentionally causes a brief failed rollout. Do it only when ready to record the demo, and restore the healthy image immediately afterward.

1. Confirm the current healthy image tag and save the current commit:
   ```powershell
   git log -1 --oneline
   Get-Content .\deploy\base\kustomization.yaml
   ```
2. Temporarily change only `newTag` in `deploy/base/kustomization.yaml` to a deliberately nonexistent tag such as `bad-demo-tag`. Commit and push that change:
   ```powershell
   git add deploy/base/kustomization.yaml
   git commit -m "demo: trigger a failed image rollout"
   git push origin main
   ```
3. Show Argo CD syncing and the failed Pods:
   ```powershell
   kubectl -n argocd get application churn-api -w
   kubectl get pods -n churn -w
   ```
4. In a second terminal, revert the bad commit immediately (use the commit SHA printed by `git commit`):
   ```powershell
   git revert --no-edit <BAD_COMMIT_SHA>
   git push origin main
   kubectl rollout status deployment/churn-api -n churn --timeout=180s
   kubectl get pods -n churn
   ```
5. Confirm Argo CD returns to `Synced` and `Healthy`, and `/health` returns HTTP 200.

Do not leave the intentionally bad image tag on `main`. Argo CD automated sync/self-heal is enabled for this application.

## 7. Submission evidence

The repository files alone do not prove the runtime tasks were performed. Capture the live Argo CD sync/rollback, four-panel Grafana dashboard under load, SLO/alert view, HPA scale evidence, generated `reports/drift_report.html`, and the completed `COST.md` in the required 5–8 minute video. Follow the course submission instructions for the profile/identity opening and Teams upload.
