"""Generate the Evidently drift report and a compact, data-quality summary."""
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

DATA_URL = "https://raw.githubusercontent.com/jode84/mlops-project-1/main/data/churn_v1.csv"
FEATURES = ["tenure_months", "monthly_charges", "contract", "internet_service", "support_calls"]


def build_current(reference: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    current = reference.sample(500, replace=True, random_state=7).reset_index(drop=True)
    current["tenure_months"] = (current["tenure_months"] * 0.4).round().astype(int)
    current["monthly_charges"] = (
        current["monthly_charges"] * 1.25 + rng.normal(0, 5, len(current))
    ).clip(lower=1)
    current.loc[rng.random(len(current)) < 0.3, "contract"] = "month-to-month"
    return current


def build_summary(reference: pd.DataFrame, current: pd.DataFrame) -> str:
    errors = []
    gaps = []
    for label, frame in (("Reference", reference), ("Current", current)):
        missing_columns = sorted(set(FEATURES) - set(frame.columns))
        if missing_columns:
            errors.append(f"{label} dataset is missing columns: {', '.join(missing_columns)}")
        if frame.empty:
            errors.append(f"{label} dataset is empty.")
        for column in FEATURES:
            if column in frame:
                missing = int(frame[column].isna().sum())
                if missing:
                    gaps.append(f"{label}: {column} has {missing} missing values.")
                if pd.api.types.is_numeric_dtype(frame[column]):
                    values = pd.to_numeric(frame[column], errors="coerce")
                    invalid = int((~np.isfinite(values.dropna())).sum())
                    if invalid:
                        errors.append(f"{label}: {column} has {invalid} non-finite numeric values.")

    common = [c for c in FEATURES if c in reference and c in current]
    for column in common:
        if not pd.api.types.is_numeric_dtype(reference[column]):
            ref_values = set(reference[column].dropna().astype(str).unique())
            cur_values = set(current[column].dropna().astype(str).unique())
            unseen = sorted(cur_values - ref_values)
            if unseen:
                gaps.append(f"{column}: current data contains unseen categories: {', '.join(unseen)}.")

    rows = []
    for column in common:
        ref, cur = reference[column], current[column]
        if pd.api.types.is_numeric_dtype(ref) and pd.api.types.is_numeric_dtype(cur):
            ref_mean, cur_mean = float(ref.mean()), float(cur.mean())
            delta = cur_mean - ref_mean
            pct = (delta / abs(ref_mean) * 100) if ref_mean else None
            change = f"{delta:+.3f}" + (f" ({pct:+.1f}%)" if pct is not None else "")
            kind = "Numeric"
        else:
            change = f"{ref.nunique()} vs {cur.nunique()} unique values"
            kind = "Categorical"
        rows.append(
            f"<tr><td>{escape(column)}</td><td>{kind}</td>"
            f"<td>{len(ref):,}</td><td>{len(cur):,}</td><td>{escape(change)}</td></tr>"
        )

    gap_items = "".join(f"<li>{escape(item)}</li>" for item in gaps) or "<li>No missing values or unseen categories were detected by these checks.</li>"
    error_items = "".join(f"<li>{escape(item)}</li>" for item in errors) or "<li>No schema, empty-dataset, or non-finite numeric validation errors were detected.</li>"
    status = "Validation needs attention" if errors else "Validation checks passed"
    table_rows = "".join(rows)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Churn data drift — executive summary</title>
<style>
:root{{--ink:#172033;--muted:#64748b;--line:#e2e8f0;--bg:#f5f7fb;--accent:#3157a4}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1050px;margin:36px auto;padding:0 20px}}h1{{font-size:30px;margin:0 0 6px}}h2{{font-size:19px;margin:0 0 12px}}
.sub{{color:var(--muted);margin-bottom:24px}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin:20px 0}}
.card,section{{background:white;border:1px solid var(--line);border-radius:12px;padding:18px}}.value{{font-size:28px;font-weight:700}}.muted{{color:var(--muted);font-size:13px}}
section{{margin:16px 0}}table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:11px;border-bottom:1px solid var(--line)}}th{{color:var(--muted);font-size:13px}}
li{{margin:7px 0}}.status{{color:var(--accent);font-weight:650}}.note{{color:var(--muted);font-size:13px;margin-top:12px}}
@media(max-width:650px){{main{{margin:20px auto}}table{{font-size:13px}}th,td{{padding:8px}}}}
</style></head><body><main>
<h1>Churn data — drift summary</h1><div class="sub">Generated from the same reference and current datasets as the Evidently report. Mean changes are descriptive, not statistical drift scores.</div>
<div class="cards">
<div class="card"><div class="muted">Reference rows</div><div class="value">{len(reference):,}</div></div>
<div class="card"><div class="muted">Current rows</div><div class="value">{len(current):,}</div></div>
<div class="card"><div class="muted">Features checked</div><div class="value">{len(common)}</div></div>
<div class="card"><div class="muted">Validation status</div><div class="status">{escape(status)}</div></div>
</div>
<section><h2>Dataset comparison</h2><table><thead><tr><th>Feature</th><th>Type</th><th>Reference rows</th><th>Current rows</th><th>Mean change / cardinality</th></tr></thead><tbody>{table_rows}</tbody></table>
<div class="note">Use drift scores and detected/not-detected decisions in the full Evidently report; this table is a descriptive comparison only.</div></section>
<section><h2>Data quality gaps</h2><ul>{gap_items}</ul><div class="note">Gap checks cover missing values and categories present in current data but absent from reference data. They are not a separate model-performance or business-gap analysis.</div></section>
<section><h2>Validation errors</h2><ul>{error_items}</ul><div class="note">These are explicit input-data validation checks, not JavaScript/browser console messages.</div></section>
<section><h2>Recommended interpretation</h2><ul>
<li>Review columns marked as drifted in the full Evidently report before retraining or changing production behavior.</li>
<li>Investigate any missing values, unseen categories, or validation errors listed above.</li>
<li>Keep the reference dataset fixed and refresh the current dataset when collecting a new monitoring window.</li>
</ul></section>
</main></body></html>"""


def main() -> None:
    reference = pd.read_csv(DATA_URL)[FEATURES]
    current = build_current(reference.dropna())
    report = Report([DataDriftPreset()])
    result = report.run(reference_data=reference.dropna(), current_data=current)

    output = Path("reports")
    output.mkdir(parents=True, exist_ok=True)
    result.save_html(str(output / "drift_report.html"))
    (output / "drift_summary.html").write_text(
        build_summary(reference, current), encoding="utf-8"
    )
    print("Generated reports/drift_report.html and reports/drift_summary.html")


if __name__ == "__main__":
    main()
