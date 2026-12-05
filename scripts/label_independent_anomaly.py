"""
label_independent_anomaly.py - does an unsupervised model find the same customers
without ever seeing the planted labels?
================================================================================
THE QUESTION: the rule score ranks refund behaviour using four signals. If an
Isolation Forest sees only behaviour - no labels, no rule score - does it flag
the same customers?

WHY THIS MATTERS: the refund layer is synthetic and the generator draws
behaviour FROM the planted label. A model that recovers the labels is showing
generator determinism, not fraud-detection skill. This script measures that
explicitly instead of hiding it.

PROTOCOL:
  - Features are customer-level behaviour only (orders, refunds, reasons, pace).
  - `fit` never receives Planted_Risk or Fraud_Risk_Score.
  - Contamination is set from review capacity (279 customers), not from the
    label rate.
  - Labels are used only AFTER scoring, to evaluate agreement.

Outputs:
  reports/label_independent_anomaly.json
  reports/label_independent_anomaly.md
Run:  python scripts/label_independent_anomaly.py
"""
from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from validate_risk_score import build_risk_table, recover_ground_truth

BASE = Path(__file__).resolve().parents[1]
ORDERS_PATH = BASE / "data" / "processed" / "zomato_with_refunds.csv"
REPORTS_DIR = BASE / "reports"
JSON_PATH = REPORTS_DIR / "label_independent_anomaly.json"
MD_PATH = REPORTS_DIR / "label_independent_anomaly.md"

REVIEW_CAPACITY = 279
SEED = 42

# Behaviour only. No label, no rule score, no tier.
FEATURES = [
    "Total_Orders",
    "Total_Refunds",
    "Refund_Rate",
    "Total_Refund_Amount",
    "Avg_Refund_Amount",
    "Reason_Repetition_Rate",
    "Avg_Reason_Length",
    "Distinct_Reasons",
    "Refunds_Per_Day",
    "Order_Span_Days",
]
LOG_FEATURES = [
    "Total_Orders",
    "Total_Refunds",
    "Total_Refund_Amount",
    "Avg_Refund_Amount",
]


def load_orders() -> pd.DataFrame:
    orders = pd.read_csv(ORDERS_PATH)
    orders["Order_Date"] = pd.to_datetime(orders["Order_Date"], dayfirst=True)
    orders["Refund_Requested"] = orders["Refund_Requested"].astype(bool)
    orders["Refund_Amount"] = pd.to_numeric(orders["Refund_Amount"], errors="coerce").fillna(0.0)
    orders["Refund_Reason"] = orders["Refund_Reason"].fillna("")
    return orders


def build_features(orders: pd.DataFrame) -> pd.DataFrame:
    """Customer-level behaviour. Deliberately excludes every label column."""
    base = (
        orders.groupby("Customer_ID")
        .agg(
            Total_Orders=("ID", "count"),
            Total_Refunds=("Refund_Requested", "sum"),
            Total_Refund_Amount=("Refund_Amount", "sum"),
            First_Order=("Order_Date", "min"),
            Last_Order=("Order_Date", "max"),
        )
        .reset_index()
    )

    refunds = orders[orders["Refund_Requested"]].copy()
    refunds["Reason_Length"] = refunds["Refund_Reason"].str.len()

    reason_counts = (
        refunds.groupby(["Customer_ID", "Refund_Reason"]).size().reset_index(name="n")
    )
    reason_totals = refunds.groupby("Customer_ID").size().reset_index(name="total")
    reasons = (
        reason_counts.sort_values(["Customer_ID", "n"], ascending=[True, False])
        .drop_duplicates("Customer_ID")
        .merge(reason_totals, on="Customer_ID")
    )
    reasons["Reason_Repetition_Rate"] = reasons["n"] / reasons["total"] * 100
    reasons = reasons[["Customer_ID", "Reason_Repetition_Rate"]]
    reason_stats = (
        refunds.groupby("Customer_ID")
        .agg(
            Avg_Reason_Length=("Reason_Length", "mean"),
            Distinct_Reasons=("Refund_Reason", "nunique"),
            First_Refund=("Order_Date", "min"),
            Last_Refund=("Order_Date", "max"),
        )
        .reset_index()
    )

    features = base.merge(reasons, on="Customer_ID", how="left").merge(
        reason_stats, on="Customer_ID", how="left"
    )
    features["Refund_Rate"] = (
        features["Total_Refunds"] / features["Total_Orders"] * 100
    ).round(2)
    features["Avg_Refund_Amount"] = np.where(
        features["Total_Refunds"] > 0,
        features["Total_Refund_Amount"] / features["Total_Refunds"],
        0.0,
    )
    features["Refunds_Per_Day"] = (
        features["Total_Refunds"]
        / ((features["Last_Refund"] - features["First_Refund"]).dt.days + 1)
    ).fillna(0.0)
    features["Order_Span_Days"] = (
        features["Last_Order"] - features["First_Order"]
    ).dt.days.fillna(0)
    features[["Reason_Repetition_Rate", "Avg_Reason_Length", "Distinct_Reasons"]] = features[
        ["Reason_Repetition_Rate", "Avg_Reason_Length", "Distinct_Reasons"]
    ].fillna(0.0)

    leaked = [c for c in features.columns if "planted" in c.lower() or "risk" in c.lower()]
    assert not leaked, f"label leakage into features: {leaked}"
    return features


def score_customers(features: pd.DataFrame) -> np.ndarray:
    """Higher score = more anomalous. Labels never enter this function."""
    matrix = features[FEATURES].astype(float).copy()
    for column in LOG_FEATURES:
        matrix[column] = np.log1p(matrix[column].clip(lower=0))
    scaled = StandardScaler().fit_transform(matrix)

    model = IsolationForest(
        n_estimators=300,
        contamination=min(0.5, REVIEW_CAPACITY / len(features)),
        random_state=SEED,
        n_jobs=-1,
    )
    model.fit(scaled)
    return -model.score_samples(scaled)


def evaluate(features: pd.DataFrame, scores: np.ndarray, orders: pd.DataFrame) -> dict:
    scored = features[["Customer_ID"]].copy()
    scored["Anomaly_Score"] = scores

    rule_pool = build_risk_table(orders)
    rule_ids = set(rule_pool["Customer_ID"])
    top_ids = set(
        scored.nlargest(REVIEW_CAPACITY, "Anomaly_Score")["Customer_ID"]
    )
    overlap = rule_ids & top_ids

    labels = recover_ground_truth()[0]
    scored["Planted_Risk"] = scored["Customer_ID"].map(labels)
    scored["Is_High"] = (scored["Planted_Risk"] == "High").astype(int)
    top = scored[scored["Customer_ID"].isin(top_ids)]

    high_total = int(scored["Is_High"].sum())
    true_positives = int(top["Is_High"].sum())
    auc = float(roc_auc_score(scored["Is_High"], scored["Anomaly_Score"]))
    ap = float(average_precision_score(scored["Is_High"], scored["Anomaly_Score"]))

    return {
        "n_customers_scored": int(len(scored)),
        "n_planted_high_in_orders": high_total,
        "review_capacity": REVIEW_CAPACITY,
        "contamination": round(REVIEW_CAPACITY / len(scored), 6),
        "features": FEATURES,
        "auc_vs_planted_high": round(auc, 4),
        "average_precision_vs_planted_high": round(ap, 4),
        "rule_pool_size": len(rule_ids),
        "isolation_top_n": len(top_ids),
        "overlap_with_rule_pool": len(overlap),
        "jaccard_with_rule_pool": round(len(overlap) / len(rule_ids | top_ids), 4),
        "rule_pool_recall_of_isolation": round(len(overlap) / len(rule_ids), 4),
        "isolation_precision_against_rule_pool": round(len(overlap) / len(top_ids), 4),
        "isolation_top_n_planted_high_precision": round(true_positives / len(top_ids), 4),
        "isolation_top_n_planted_high_recall": round(true_positives / high_total, 4),
        "disagreement": {
            "rule_only": len(rule_ids - top_ids),
            "isolation_only": len(top_ids - rule_ids),
        },
        "caveat": (
            "The refund layer is synthetic and generated from the planted label. "
            "High agreement measures generator determinism and consistency, not "
            "real-world fraud-detection skill. Labels were not used to fit."
        ),
    }


def write_report(metrics: dict) -> None:
    REPORTS_DIR.mkdir(exist_ok=True)
    JSON_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    lines = [
        "# Label-independent anomaly check",
        "",
        "> Generated by `scripts/label_independent_anomaly.py`. The Isolation Forest",
        "> fits on customer behaviour only. Planted labels are used after scoring,",
        "> for evaluation, and never as input.",
        "",
        "## What was asked",
        "",
        "Does an unsupervised model recover the same customers as the four-signal",
        "rule score without seeing the labels?",
        "",
        "## Protocol",
        "",
        f"- Customers scored: **{metrics['n_customers_scored']:,}**",
        f"- Features: {', '.join(f'`{f}`' for f in metrics['features'])}",
        f"- Review capacity: **{metrics['review_capacity']}** customers",
        f"- Contamination: **{metrics['contamination']:.4f}** (capacity / customers, not the label rate)",
        "- `IsolationForest(n_estimators=300, random_state=42)`",
        "",
        "## Results",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| ROC-AUC vs planted High (evaluation only) | {metrics['auc_vs_planted_high']:.4f} |",
        f"| Average precision vs planted High | {metrics['average_precision_vs_planted_high']:.4f} |",
        f"| Rule pool size | {metrics['rule_pool_size']} |",
        f"| Isolation top-{metrics['isolation_top_n']} overlap with rule pool | {metrics['overlap_with_rule_pool']} |",
        f"| Jaccard overlap | {metrics['jaccard_with_rule_pool']:.4f} |",
        f"| Isolation precision against rule pool | {metrics['isolation_precision_against_rule_pool']:.4f} |",
        f"| Isolation recall of rule pool | {metrics['rule_pool_recall_of_isolation']:.4f} |",
        f"| Isolation top-{metrics['isolation_top_n']} planted-High precision | {metrics['isolation_top_n_planted_high_precision']:.4f} |",
        f"| Isolation top-{metrics['isolation_top_n']} planted-High recall | {metrics['isolation_top_n_planted_high_recall']:.4f} |",
        f"| Rule-only customers | {metrics['disagreement']['rule_only']} |",
        f"| Isolation-only customers | {metrics['disagreement']['isolation_only']} |",
        "",
        "## What this means",
        "",
        metrics["caveat"],
        "",
        "The useful question is not whether the forest wins. It is whether the",
        "rule score is picking up behaviour that a label-blind model also finds.",
        "Where the two disagree, the disagreement is the review queue: customers",
        "one method sees and the other misses.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "python scripts/label_independent_anomaly.py",
        "python -m pytest tests/test_label_independent_anomaly.py -q",
        "```",
        "",
    ]
    MD_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> dict:
    orders = load_orders()
    features = build_features(orders)
    scores = score_customers(features)
    metrics = evaluate(features, scores, orders)
    write_report(metrics)
    print(json.dumps(metrics, indent=2))
    print(f"\nWrote {JSON_PATH.name} and {MD_PATH.name}")
    return metrics


if __name__ == "__main__":
    main()
