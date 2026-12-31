# Cloud cost comparison: AKS vs Azure Container Apps

**Important:** The amounts below are planning ranges, not a live Azure quote. Prices vary by region, SKU, uptime, storage, egress and log ingestion. Before submission, validate the exact configuration in the Azure Pricing Calculator and record its date and region.

## Assumptions

- One small FastAPI churn API, Linux containers, modest traffic.
- AKS: two small worker nodes running 730 hours/month, one standard load balancer, small disks and basic monitoring.
- Azure Container Apps: one app with scale-to-zero, modest CPU/memory while active and limited logs.
- No database, GPU, high availability zones or significant outbound traffic.

## Illustrative monthly USD range

| Cost item | AKS | Azure Container Apps |
|---|---:|---:|
| Compute | $60–$90 | $0–$15 |
| Cluster management / platform | $0–$73 | Included in consumption model |
| Networking | $15–$25 | $0–$10 |
| Storage and monitoring | $10–$25 | $5–$15 |
| **Estimated total** | **$85–$213** | **$5–$40** |

These are indicative ranges only; do not submit them as a provider quote. AKS control-plane pricing depends on the selected tier, while worker nodes remain billable. Container Apps can reduce idle compute cost through scale-to-zero, but active usage and logging are billable.

## Recommendation

AKS fits this lab because it explicitly demonstrates Kubernetes, Gateway API, HPA and Argo CD. For a small production HTTP API with intermittent traffic and no need for direct Kubernetes control, Container Apps is usually simpler to operate and may cost less at low utilization.

## Required pricing evidence

Use the [Azure Pricing Calculator](https://azure.microsoft.com/pricing/calculator/) and record:
1. Region and pricing date.
2. AKS tier, node VM SKU/count/hours, load balancer, disks and monitoring.
3. Container Apps vCPU-seconds, GiB-seconds, request volume and log ingestion.
4. Monthly totals and assumptions.


## Part 2 LLM cost evidence

The local Ollama agent cost model and the measured before/after cache optimisation are documented in [finops/COST-REPORT.md](finops/COST-REPORT.md). Run the cache benchmark and attach its generated JSON before reporting measured unit costs; the existing Azure ranges above remain planning estimates only.
