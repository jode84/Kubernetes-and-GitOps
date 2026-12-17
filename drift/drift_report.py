"""Create an Evidently drift report from the Lab 3 reference data."""
from pathlib import Path

import numpy as np
import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

DATA_URL = "https://raw.githubusercontent.com/jode84/mlops-project-1/main/data/churn_v1.csv"
FEATURES = ["tenure_months", "monthly_charges", "contract", "internet_service", "support_calls"]


def main() -> None:
    reference = pd.read_csv(DATA_URL)[FEATURES].dropna()
    rng = np.random.default_rng(7)
    current = reference.sample(500, replace=True, random_state=7).reset_index(drop=True)
    current["tenure_months"] = (current["tenure_months"] * 0.4).round().astype(int)
    current["monthly_charges"] = (current["monthly_charges"] * 1.25 + rng.normal(0, 5, len(current))).clip(lower=1)
    current.loc[rng.random(len(current)) < 0.3, "contract"] = "month-to-month"

    report = Report([DataDriftPreset()])
    result = report.run(reference_data=reference, current_data=current)
    output = Path("reports/drift_report.html")
    output.parent.mkdir(parents=True, exist_ok=True)
    result.save_html(str(output))
    print(f"Generated {output}")


if __name__ == "__main__":
    main()
