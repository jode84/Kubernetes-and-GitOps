# Drift report outputs

Run `python drift/drift_report.py` after installing `drift/requirements.txt`.

The generator produces two complementary files:

- `drift_report.html`: the full Evidently DataDriftPreset report. This is the authoritative source for drift detection, per-column tests, scores, and distribution visualizations.
- `drift_summary.html`: a lightweight executive summary generated from the same reference/current data. It reports row counts, descriptive feature comparisons, missing values, unseen categorical values, and explicit input validation errors.

The summary does not invent drift scores or label ordinary browser/JavaScript messages as data errors. Its gap checks are limited to data-quality gaps (missing values and unseen categories), not business or model-performance gap analysis.

Install dependencies with `python -m pip install -r drift/requirements.txt`. The GitHub Actions workflow generates and commits both reports on manual runs or changes under `drift/`.
