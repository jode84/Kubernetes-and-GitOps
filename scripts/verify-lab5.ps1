# Read-only Lab 5 preflight checks for Windows PowerShell.
# Run from any directory: powershell -ExecutionPolicy Bypass -File .\scripts\verify-lab5.ps1
$ErrorActionPreference = "Continue"
$repo = Join-Path $env:USERPROFILE "Kubernetes-and-GitOps"
$gateway = "http://127.0.0.1"

function Section([string]$name) {
    Write-Host ""
    Write-Host ("===== " + $name + " =====") -ForegroundColor Cyan
}

function Run([string]$label, [scriptblock]$command) {
    Write-Host ("--- " + $label) -ForegroundColor Yellow
    & $command
    if ($LASTEXITCODE -ne $null -and $LASTEXITCODE -ne 0) {
        Write-Host ("Command exit code: " + $LASTEXITCODE) -ForegroundColor DarkYellow
    }
}

Section "LOCAL REPOSITORY"
if (Test-Path (Join-Path $repo ".git")) {
    Set-Location $repo
    git remote -v
    git status --short --branch
    git log -1 --oneline
} else {
    Write-Host "Repository folder not found: $repo" -ForegroundColor Red
}

Section "KUBERNETES CLUSTER"
Run "Cluster nodes" { kubectl get nodes -o wide }
Run "Churn pods" { kubectl get pods -n churn -o wide }
Run "Deployment and service" { kubectl get deployment,service -n churn }
Run "HPA" { kubectl get hpa -n churn }
Run "Pod CPU and memory (Metrics Server)" { kubectl top pods -n churn }
Run "Metrics APIService" { kubectl get apiservice v1beta1.metrics.k8s.io }

Section "GITOPS"
Run "Argo CD application" { kubectl -n argocd get application churn-api }
Run "Gateway" { kubectl get gateway -n churn }
Run "HTTPRoute" { kubectl get httproute -n churn }

Section "OBSERVABILITY"
Run "Monitoring pods" { kubectl get pods -n monitoring }
Run "ServiceMonitor" { kubectl get servicemonitor -n churn }
Run "Prometheus rules" { kubectl get prometheusrule -n churn }

Section "GATEWAY API SMOKE TESTS"
try {
    $health = Invoke-WebRequest -Uri "$gateway/health" -UseBasicParsing -TimeoutSec 10
    Write-Host ("GET /health -> HTTP " + [int]$health.StatusCode) -ForegroundColor Green
} catch {
    Write-Host ("GET /health failed: " + $_.Exception.Message) -ForegroundColor Red
}
try {
    $metrics = Invoke-WebRequest -Uri "$gateway/metrics" -UseBasicParsing -TimeoutSec 10
    Write-Host ("GET /metrics -> HTTP " + [int]$metrics.StatusCode) -ForegroundColor Green
    $sample = ($metrics.Content -split "`n" | Where-Object { $_ -match "^(http_requests_total|http_request_duration_seconds_count|churn_prediction_probability_count)" } | Select-Object -First 8)
    $sample | ForEach-Object { Write-Host $_ }
} catch {
    Write-Host ("GET /metrics failed: " + $_.Exception.Message) -ForegroundColor Red
}

Write-Host ""
Write-Host "Read-only checks completed. No Kubernetes resources or Git files were changed." -ForegroundColor Green
Write-Host "Note: keep 'minikube tunnel' running while testing the Gateway at 127.0.0.1."
