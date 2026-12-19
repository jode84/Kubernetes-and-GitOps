# Apply the committed Lab 5 monitoring resources.
# Run from the Kubernetes-and-GitOps repository root in PowerShell.
$ErrorActionPreference = "Stop"

function Invoke-KubectlApplyWithRetry {
    param(
        [Parameter(Mandatory = $true)][string]$Manifest,
        [Parameter(Mandatory = $true)][string]$ResourceName
    )

    for ($attempt = 1; $attempt -le 3; $attempt++) {
        Write-Host "Applying $ResourceName (attempt $attempt of 3)..." -ForegroundColor Cyan
        kubectl apply -f $Manifest
        if ($LASTEXITCODE -eq 0) {
            return
        }

        if ($attempt -lt 3) {
            Write-Warning "Apply failed. Waiting 15 seconds before retrying..."
            Start-Sleep -Seconds 15
        }
    }

    throw "$ResourceName apply failed after 3 attempts. Check Kubernetes API/etcd health before retrying."
}

Invoke-KubectlApplyWithRetry -Manifest ".\monitoring\dashboard-configmap.yaml" -ResourceName "Grafana dashboard ConfigMap"
Invoke-KubectlApplyWithRetry -Manifest ".\monitoring\slo-rules.yaml" -ResourceName "Prometheus SLO rules"

Write-Host "Checking monitoring resources..." -ForegroundColor Cyan
kubectl get configmap ai381-churn-dashboard -n monitoring
if ($LASTEXITCODE -ne 0) { throw "Grafana dashboard ConfigMap was not found in monitoring namespace." }

kubectl get prometheusrule churn-api-slo -n churn
if ($LASTEXITCODE -ne 0) { throw "Prometheus SLO rules were not found in churn namespace." }

kubectl get pods -n monitoring
if ($LASTEXITCODE -ne 0) { throw "Could not list monitoring pods." }

Write-Host ""
Write-Host "Resources applied. Refresh Grafana and open Dashboards > AI381." -ForegroundColor Green
Write-Host "This script does not install Helm releases or change application workloads." -ForegroundColor Yellow
