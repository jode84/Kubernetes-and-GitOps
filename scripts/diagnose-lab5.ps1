# Read-only deep diagnostics for Lab 5 on Windows PowerShell.
# Run from the repository root:
# powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\diagnose-lab5.ps1
$ErrorActionPreference = "Continue"

function Section([string]$name) {
    Write-Host ""
    Write-Host ("===== " + $name + " =====") -ForegroundColor Cyan
}
function Run([string]$label, [scriptblock]$command) {
    Write-Host ("--- " + $label) -ForegroundColor Yellow
    & $command 2>&1
}

Section "CLUSTER AND NODE HEALTH"
Run "Minikube status" { minikube status }
Run "Nodes" { kubectl get nodes -o wide }
Run "Node conditions and capacity" { kubectl describe node minikube }
Run "Recent cluster events" { kubectl get events -A --sort-by=.lastTimestamp | Select-Object -Last 70 }

Section "METRICS SERVER"
Run "Metrics server pods and endpoints" {
    kubectl get deployment,pods,service,endpoints -n kube-system -l k8s-app=metrics-server -o wide
}
Run "Metrics server APIService details" { kubectl describe apiservice v1beta1.metrics.k8s.io }
Run "Metrics server deployment details" { kubectl describe deployment metrics-server -n kube-system }
Run "Metrics server current logs" { kubectl logs -n kube-system deployment/metrics-server --all-containers=true --tail=100 }

Section "APPLICATION AND HPA"
Run "Churn resources" { kubectl get pods,deployments,services,hpa -n churn -o wide }
Run "HPA details" { kubectl describe hpa churn-api -n churn }
Run "Churn pod descriptions" { kubectl describe pods -n churn -l app=churn-api }
Run "Churn recent logs" { kubectl logs -n churn -l app=churn-api --all-containers=true --since=20m --tail=80 --prefix }

Section "ARGO CD"
Run "Application details" { kubectl describe application churn-api -n argocd }
Run "Argo CD unhealthy pods" {
    kubectl get pods -n argocd --field-selector=status.phase!=Running -o wide
}

Section "GATEWAY API AND ENVOY"
Run "Gateway API resources" { kubectl get gatewayclass,gateway,httproute -A -o wide }
Run "GatewayClass details" { kubectl describe gatewayclass eg }
Run "Gateway details" { kubectl describe gateway churn-gateway -n churn }
Run "HTTPRoute details" { kubectl describe httproute churn-api -n churn }
Run "Envoy Gateway resources" { kubectl get pods,deployments,services,endpoints -n envoy-gateway-system -o wide }
Run "Envoy Gateway controller logs" {
    kubectl logs -n envoy-gateway-system deployment/envoy-gateway --all-containers=true --tail=100
}

Section "MONITORING FAILURES"
Run "Monitoring workloads" { kubectl get pods,deployments,services,endpoints -n monitoring -o wide }
Run "Monitoring pod details" {
    kubectl describe pods -n monitoring | Select-String -Pattern "Name:|Namespace:|Status:|Reason:|Message:|Restart Count:|Last State:|Warning|Events:" -Context 0,2
}
Run "Operator current logs" {
    kubectl logs -n monitoring deployment/monitoring-kube-prometheus-operator --all-containers=true --tail=120
}
Run "Operator previous logs" {
    kubectl logs -n monitoring deployment/monitoring-kube-prometheus-operator --all-containers=true --previous --tail=100
}
Run "kube-state-metrics current logs" {
    kubectl logs -n monitoring deployment/monitoring-kube-state-metrics --all-containers=true --tail=120
}
Run "kube-state-metrics previous logs" {
    kubectl logs -n monitoring deployment/monitoring-kube-state-metrics --all-containers=true --previous --tail=100
}
Run "Prometheus rules and ServiceMonitor" {
    kubectl get servicemonitor,prometheusrule -n churn -o yaml
}

Write-Host ""
Write-Host "Deep diagnostics finished. This script is read-only; it does not apply, delete, restart, or patch resources." -ForegroundColor Green
