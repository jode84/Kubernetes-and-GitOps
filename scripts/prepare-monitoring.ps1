# Apply the committed Lab 5 monitoring resources.
# Run from the Kubernetes-and-GitOps repository root in PowerShell.
$ErrorActionPreference = "Stop"

Write-Host "Applying Grafana dashboard ConfigMap..." -ForegroundColor Cyan
kubectl apply -f .\monitoring\dashboard-configmap.yaml
if ($LASTEXITCODE -ne 0) { throw "Dashboard ConfigMap apply failed." }

Write-Host "Applying Prometheus SLO rules..." -ForegroundColor Cyan
kubectl apply -f .\monitoring\slo-rules.yaml
if ($LASTEXITCODE -ne 0) { throw "PrometheusRule apply failed." }

Write-Host "Checking monitoring resources..." -ForegroundColor Cyan
kubectl get configmap ai381-churn-dashboard -n monitoring
kubectl get prometheusrule churn-api-slo -n monitoring
kubectl get pods -n monitoring

Write-Host ""
Write-Host "Resources applied. Refresh Grafana and open Dashboards > AI381." -ForegroundColor Green
Write-Host "This script does not install Helm releases or change application workloads." -ForegroundColor Yellow
