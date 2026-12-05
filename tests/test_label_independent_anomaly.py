"""
test_label_independent_anomaly.py - the label-blind check cannot drift.
=======================================================================
Pins reports/label_independent_anomaly.json (written by
scripts/label_independent_anomaly.py) and proves the feature builder never
accepts a label column.

Run:  python -m pytest tests/test_label_independent_anomaly.py -v
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))

import label_independent_anomaly as lia  # noqa: E402

METRICS_PATH = os.path.join(BASE, "reports", "label_independent_anomaly.json")
REPORT_PATH = os.path.join(BASE, "reports", "label_independent_anomaly.md")


@pytest.fixture()
def tiny_orders():
    return pd.DataFrame(
        {
            "ID": ["o1", "o2", "o3", "o4", "o5", "o6"],
            "Customer_ID": ["C1", "C1", "C1", "C2", "C2", "C3"],
            "Order_Date": pd.to_datetime(
                [
                    "2022-03-01",
                    "2022-03-05",
                    "2022-03-10",
                    "2022-03-02",
                    "2022-03-09",
                    "2022-03-04",
                ]
            ),
            "Refund_Requested": [True, True, False, False, False, True],
            "Refund_Amount": [100.0, 50.0, 0.0, 0.0, 0.0, 25.0],
            "Refund_Reason": ["A", "A", "", "", "", "B"],
        }
    )


def test_feature_builder_excludes_labels(tiny_orders):
    features = lia.build_features(tiny_orders)
    forbidden = {"planted_risk", "fraud_risk_score", "risk_tier", "is_high"}
    assert forbidden.isdisjoint({c.lower() for c in features.columns})
    assert not any("planted" in c.lower() for c in features.columns)


def test_one_row_per_customer_and_rates(tiny_orders):
    features = lia.build_features(tiny_orders).set_index("Customer_ID")
    assert len(features) == 3
    assert features.loc["C1", "Total_Orders"] == 3
    assert features.loc["C1", "Total_Refunds"] == 2
    assert features.loc["C1", "Refund_Rate"] == pytest.approx(66.67, abs=0.01)
    assert features.loc["C1", "Reason_Repetition_Rate"] == pytest.approx(100.0)
    assert features.loc["C2", "Refund_Rate"] == 0.0
    assert features.loc["C2", "Avg_Refund_Amount"] == 0.0


def test_scores_are_deterministic(tiny_orders):
    features = lia.build_features(tiny_orders)
    first = lia.score_customers(features)
    second = lia.score_customers(features)
    assert np.allclose(first, second)


def test_feature_list_has_no_label_columns():
    assert not any("planted" in c.lower() for c in lia.FEATURES)
    assert "Fraud_Risk_Score" not in lia.FEATURES
    assert "Risk_Tier" not in lia.FEATURES


@pytest.fixture(scope="module")
def metrics():
    assert os.path.exists(METRICS_PATH), (
        "reports/label_independent_anomaly.json missing - "
        "run scripts/label_independent_anomaly.py"
    )
    with open(METRICS_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def test_report_files_exist(metrics):
    assert os.path.exists(REPORT_PATH)
    assert metrics["features"] == lia.FEATURES


def test_report_metrics_are_sane(metrics):
    assert metrics["n_customers_scored"] > 9_000
    assert metrics["isolation_top_n"] == lia.REVIEW_CAPACITY
    assert 0.0 <= metrics["auc_vs_planted_high"] <= 1.0
    assert 0.0 <= metrics["average_precision_vs_planted_high"] <= 1.0
    assert 0 <= metrics["overlap_with_rule_pool"] <= lia.REVIEW_CAPACITY
    assert 0.0 <= metrics["jaccard_with_rule_pool"] <= 1.0
    assert metrics["disagreement"]["rule_only"] >= 0
    assert metrics["disagreement"]["isolation_only"] >= 0


def test_report_pins_the_current_result(metrics):
    # Wide enough to survive sklearn version changes, tight enough to catch
    # a data or protocol regression.
    assert metrics["auc_vs_planted_high"] == pytest.approx(0.98, abs=0.02)
    assert metrics["overlap_with_rule_pool"] == pytest.approx(137, abs=10)
