# AI381 Lab 5 — Final submission checklist

Use this checklist on the laptop before submitting. A committed file is not proof that its live demonstration passed.

## A. Repository and CI
- [ ] Open `https://github.com/jode84/Kubernetes-and-GitOps` and confirm the latest commit is on `main`.
- [ ] Confirm the Lab 5 validation GitHub Actions run is green.
- [ ] Confirm `reports/drift_report.html` opens in the repository.
- [ ] Keep `repo.txt` with the repository URL ready for Teams.

## B. Live cluster evidence
- [ ] `kubectl get nodes` shows the Minikube node Ready.
- [ ] `kubectl get pods -n churn` shows the API pods Ready.
- [ ] `kubectl get hpa -n churn` shows metrics and current/desired replicas.
- [ ] `kubectl -n argocd get application churn-api` shows the final app Synced/Healthy.
- [ ] API `/health` returns HTTP 200.
- [ ] Run `powershell -ExecutionPolicy Bypass -File .\\scripts\\prepare-monitoring.ps1` to apply the Grafana dashboard ConfigMap and SLO rules. Refresh Grafana → Dashboards → AI381, then show all four panels with real traffic.
- [ ] Prometheus shows the four rules from `monitoring/slo-rules.yaml` loaded. An OK rule is not a firing alert.
- [ ] Run `loadtest/k6.js`; capture the actual k6 summary and HPA behavior. Report failures honestly.
- [ ] Perform the controlled bad-image GitOps rollback only when ready to record; revert immediately and verify healthy pods and API health.

## C. Cost evidence
- [ ] Open the Azure Pricing Calculator.
- [ ] Record the actual region, date, selected SKUs, node count/hours, networking/storage/monitoring assumptions, Container Apps vCPU/GiB/request assumptions, and monthly totals.
- [ ] Update `COST.md` with the calculator results. The current ranges are illustrative planning estimates, not a provider quote.

## D. Video and Teams
- [ ] Record a 5–8 minute video in your own voice, with your face visible and the required profile name/student ID visible at the start.
- [ ] Show real cluster, Argo CD, rollback, Grafana, k6/HPA, SLO, drift report and cost evidence. Do not claim a test passed unless the displayed output proves it.
- [ ] Export at 720p or better and name it `StudentID_FirstName_LastName_Lab5.mp4`.
- [ ] Upload the video and `repo.txt` to AI381 MLOPs → Assignments → Lab 5 → Add work → Turn in.

## Priority if time is short
1. Verify the healthy API, pods, Argo CD and monitoring.
2. Capture dashboard and k6/HPA evidence.
3. Record the video and submit both files before the deadline.
4. Do the controlled rollback only if there is enough time to restore and verify the healthy deployment.
