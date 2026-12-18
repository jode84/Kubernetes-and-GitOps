# AI381 Lab 5 — 5–8 minute video script

> Replace the bracketed identity fields with your own details. Record in your own voice and keep your face visible in picture-in-picture. Do not claim a test passed unless the live output shown on screen confirms it.

## 0:00–0:30 — Identity and lab
- Open the university e-learning profile so your name and student ID are visible for at least five seconds.
- Say: “My name is [Full Name], student ID [Student ID]. This is my AI381 Lab 5 demonstration, recorded on [Date].”
- In PowerShell run the course-required identity echo command, substituting your own ID:
  `echo "AI381 [StudentID] $(Get-Date)"`

## 0:30–1:30 — Kubernetes deployment
- Show `kubectl get nodes`, `kubectl get pods -n churn`, and `kubectl get hpa -n churn`.
- Explain the Deployment, Service, readiness/liveness probes, resource requests/limits, security context and HPA in `deploy/base/`.
- Show `kubectl get servicemonitor,prometheusrule -n churn`.

## 1:30–2:30 — GitOps and rollback
- Show the Argo CD application `churn-api` and its current Synced/Healthy state.
- Show the commit history and CI evidence on GitHub.
- Demonstrate the controlled bad-image rollout and the revert only if you can restore the healthy image immediately. Show the failed rollout, revert commit, successful rollout, and final Argo CD state. Never leave the bad tag deployed.

## 2:30–4:00 — Observability and load
- Open Grafana dashboard “AI381 Churn API” and explain request rate, p95 latency, error ratio, and request status panels.
- Start the committed k6 test and show its actual summary. In another terminal show `kubectl get hpa -n churn -w` and describe the observed replica count.
- Do not state that thresholds passed unless the k6 output confirms it.

## 4:00–5:00 — SLO and drift
- Show Prometheus rules/alerts and explain the 99% availability and 300 ms p95 latency objectives.
- Open `reports/drift_report.html` and explain the reference/current data comparison and drift report.

## 5:00–6:00 — Cost and reflection
- Open `COST.md`. Explain the AKS vs Azure Container Apps assumptions and clearly identify the figures as illustrative planning ranges until verified in the Azure Pricing Calculator.
- Reflect on what you learned about Kubernetes deployment, GitOps reconciliation/rollback, autoscaling, and monitoring.

## Final submission check
- Keep the final video between 5 and 8 minutes, 720p or better, readable terminal font (at least 14 pt), face visible, own voice.
- Name it `StudentID_FirstName_LastName_Lab5.mp4`.
- Upload the video and `repo.txt` to AI381 MLOPs Teams → Assignments → Lab 5 → Add work → Turn in.
