"""Rule-based customer inactivity risk scoring informed by observed purchase gap distributions."""

from datetime import date
from typing import Any

import numpy as np
import pandas as pd

from app.analytics.formatting import safe_divide, safe_round
from app.ml.preprocessing import InvalidMLRequestError, prepare_ml_dataframe

CUSTOMER_RISK_REQUIRED_COLUMNS: tuple[str, ...] = (
    "customer_id",
    "order_id",
    "order_date",
    "revenue_inr",
)

FALLBACK_THRESHOLDS = (30.0, 60.0, 90.0)


def compute_customer_inactivity_risk(
    raw_df: pd.DataFrame,
    *,
    dataset_id: int,
    reference_date_override: date | None = None,
    watchlist_days: float | None = None,
    inactivity_risk_days: float | None = None,
    long_inactive_days: float | None = None,
    segment_filter: str | None = None,
    risk_category_filter: str | None = None,
    search: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    """Classify customers into transparent inactivity categories without inventing churn labels."""
    prepared = prepare_ml_dataframe(
        raw_df,
        required_columns=CUSTOMER_RISK_REQUIRED_COLUMNS,
        context="customer inactivity risk analysis",
    )
    df = prepared.df

    excluded_missing_customer_id = int(df["customer_id"].isna().sum())
    valid_cust = df.dropna(subset=["customer_id"]).copy()
    excluded_missing_dates = int(valid_cust["order_date"].isna().sum())
    work = valid_cust.dropna(subset=["order_date"]).copy()

    warnings = list(prepared.warnings)
    if excluded_missing_customer_id > 0:
        warnings.append(
            f"{excluded_missing_customer_id} record(s) with missing customer_id were excluded."
        )
    if excluded_missing_dates > 0:
        warnings.append(
            f"{excluded_missing_dates} record(s) with missing order_date were excluded."
        )

    if work.empty:
        return {
            "dataset_id": dataset_id,
            "reference_date": None,
            "classification_basis": "rule_based_inactivity_indicator_not_verified_churn",
            "available_segments": [],
            "thresholds": {
                "source": "unavailable",
                "watchlist_days": FALLBACK_THRESHOLDS[0],
                "inactivity_risk_days": FALLBACK_THRESHOLDS[1],
                "long_inactive_days": FALLBACK_THRESHOLDS[2],
                "observed_gap_count": 0,
            },
            "summary": {
                "total_customers": 0,
                "recently_active_count": 0,
                "watchlist_count": 0,
                "inactivity_risk_count": 0,
                "long_inactive_count": 0,
            },
            "excluded_missing_customer_id": excluded_missing_customer_id,
            "excluded_missing_dates": excluded_missing_dates,
            "warnings": warnings,
            "methodology": (
                "No valid customer_id + order_date records exist to compute inactivity risk."
            ),
            "customers": [],
        }

    max_order_ts = work["order_date"].max().floor("D")
    ref_ts = pd.Timestamp(reference_date_override) if reference_date_override else max_order_ts
    if ref_ts < max_order_ts:
        raise InvalidMLRequestError(
            f"reference_date ({ref_ts.strftime('%Y-%m-%d')}) cannot precede the dataset's "
            f"latest order_date ({max_order_ts.strftime('%Y-%m-%d')})."
        )

    # Calculate empirical distribution of gaps between distinct purchase dates per customer
    work["order_day"] = work["order_date"].dt.floor("D")
    unique_cust_dates = (
        work[["customer_id", "order_day"]]
        .drop_duplicates()
        .sort_values(["customer_id", "order_day"])
    )
    unique_cust_dates["gap_days"] = (
        unique_cust_dates.groupby("customer_id")["order_day"].diff().dt.days
    )
    observed_gaps = unique_cust_dates["gap_days"].dropna().to_numpy(dtype=float)

    if (
        watchlist_days is not None
        or inactivity_risk_days is not None
        or long_inactive_days is not None
    ):
        w_days = float(watchlist_days if watchlist_days is not None else FALLBACK_THRESHOLDS[0])
        r_days = float(
            inactivity_risk_days if inactivity_risk_days is not None else FALLBACK_THRESHOLDS[1]
        )
        l_days = float(
            long_inactive_days if long_inactive_days is not None else FALLBACK_THRESHOLDS[2]
        )
        if not (0 < w_days < r_days < l_days):
            raise InvalidMLRequestError(
                "Inactivity thresholds must satisfy 0 < watchlist_days < inactivity_risk_days < long_inactive_days."
            )
        threshold_source = "user_configured"
        gap_stats: dict[str, float | None] = {
            "p50": safe_round(float(np.percentile(observed_gaps, 50)), 1) if observed_gaps.size else None,
            "p75": safe_round(float(np.percentile(observed_gaps, 75)), 1) if observed_gaps.size else None,
            "p90": safe_round(float(np.percentile(observed_gaps, 90)), 1) if observed_gaps.size else None,
        }
    elif observed_gaps.size >= 10:
        p50 = float(np.percentile(observed_gaps, 50))
        p75 = float(np.percentile(observed_gaps, 75))
        p90 = float(np.percentile(observed_gaps, 90))
        w_days = max(14.0, round(p50, 1))
        r_days = max(w_days + 10.0, round(p75, 1))
        l_days = max(r_days + 15.0, round(p90, 1))
        threshold_source = "empirical_purchase_gap_percentiles"
        gap_stats = {"p50": safe_round(p50, 1), "p75": safe_round(p75, 1), "p90": safe_round(p90, 1)}
    else:
        w_days, r_days, l_days = FALLBACK_THRESHOLDS
        threshold_source = "fallback_default_thresholds"
        gap_stats = {"p50": None, "p75": None, "p90": None}
        warnings.append(
            f"Fewer than 10 inter-purchase gaps observed ({observed_gaps.size}); "
            "using fallback inactivity thresholds (30 / 60 / 90 days)."
        )

    agg_spec: dict[str, tuple[str, Any]] = {
        "last_purchase_ts": ("order_day", "max"),
        "first_purchase_ts": ("order_day", "min"),
        "order_count": ("order_id", "nunique"),
        "total_revenue": ("revenue_inr", "sum"),
    }
    if "customer_segment" in work.columns:
        agg_spec["customer_segment"] = ("customer_segment", "first")
    if "region" in work.columns:
        agg_spec["region"] = ("region", "first")

    grouped = work.groupby("customer_id", as_index=False).agg(**agg_spec)
    per_cust_avg_gap = (
        unique_cust_dates.groupby("customer_id")["gap_days"].mean().dropna().to_dict()
    )

    records: list[dict[str, Any]] = []
    counts = {
        "Recently Active": 0,
        "Watchlist": 0,
        "Inactivity Risk": 0,
        "Long Inactive": 0,
    }

    for _, row in grouped.iterrows():
        cid = str(row["customer_id"])
        last_ts = row["last_purchase_ts"]
        first_ts = row["first_purchase_ts"]
        days_since = int((ref_ts - last_ts).days)
        order_count = int(row["order_count"])
        revenue = safe_round(float(row["total_revenue"]), 2)
        span_days = int((last_ts - first_ts).days)
        avg_gap = (
            safe_round(float(per_cust_avg_gap[cid]), 1)
            if cid in per_cust_avg_gap
            else None
        )
        freq_per_month = (
            safe_round(safe_divide(order_count, span_days / 30.0, decimals=2), 2)
            if span_days >= 30 and order_count >= 2
            else None
        )

        if days_since >= l_days:
            category = "Long Inactive"
            reason = (
                f"No purchase recorded for {days_since} days since {last_ts.strftime('%Y-%m-%d')} "
                f"(>= {l_days:.0f}-day long-inactive threshold)."
            )
        elif days_since >= r_days:
            category = "Inactivity Risk"
            reason = (
                f"No purchase recorded for {days_since} days since {last_ts.strftime('%Y-%m-%d')} "
                f"(between {r_days:.0f} and {l_days:.0f} days)."
            )
        elif days_since >= w_days:
            category = "Watchlist"
            reason = (
                f"Last purchase was {days_since} days ago on {last_ts.strftime('%Y-%m-%d')} "
                f"(between {w_days:.0f} and {r_days:.0f} days)."
            )
        else:
            category = "Recently Active"
            reason = (
                f"Purchased {days_since} days ago on {last_ts.strftime('%Y-%m-%d')} "
                f"(within {w_days:.0f}-day active window)."
            )

        counts[category] += 1
        recency_component = min(85.0, (days_since / max(l_days, 1.0)) * 85.0)
        single_order_component = 15.0 if order_count == 1 else 0.0
        risk_score = safe_round(min(100.0, recency_component + single_order_component), 1)

        seg_val = (
            str(row["customer_segment"])
            if "customer_segment" in row and pd.notna(row["customer_segment"])
            else None
        )
        reg_val = (
            str(row["region"])
            if "region" in row and pd.notna(row["region"])
            else None
        )

        records.append(
            {
                "customer_id": cid,
                "customer_segment": seg_val,
                "region": reg_val,
                "last_purchase_date": last_ts.strftime("%Y-%m-%d"),
                "days_since_last_purchase": days_since,
                "order_count": order_count,
                "total_revenue": revenue,
                "purchase_frequency_per_month": freq_per_month,
                "avg_days_between_purchases": avg_gap,
                "risk_category": category,
                "risk_score": risk_score,
                "reason": reason,
            }
        )

    # Apply optional view filters while preserving whole-dataset summary counts above
    filtered_records = records
    if segment_filter and segment_filter.strip():
        seg_q = segment_filter.strip().lower()
        filtered_records = [
            r for r in filtered_records if (r["customer_segment"] or "").lower() == seg_q
        ]
    if risk_category_filter and risk_category_filter.strip():
        cat_q = risk_category_filter.strip().lower()
        filtered_records = [
            r for r in filtered_records if r["risk_category"].lower() == cat_q
        ]
    if search and search.strip():
        q = search.strip().lower()
        filtered_records = [
            r
            for r in filtered_records
            if q in r["customer_id"].lower()
            or q in (r["customer_segment"] or "").lower()
            or q in (r["region"] or "").lower()
        ]

    filtered_records.sort(
        key=lambda item: (-item["days_since_last_purchase"], -item["total_revenue"], item["customer_id"])
    )
    if limit > 0:
        filtered_records = filtered_records[:limit]

    available_segments = (
        sorted(
            {
                str(val).strip()
                for val in work["customer_segment"].dropna().tolist()
                if str(val).strip()
            }
        )
        if "customer_segment" in work.columns
        else []
    )

    return {
        "dataset_id": dataset_id,
        "reference_date": ref_ts.strftime("%Y-%m-%d"),
        "classification_basis": "rule_based_inactivity_indicator_not_verified_churn",
        "available_segments": available_segments,
        "thresholds": {
            "source": threshold_source,
            "watchlist_days": w_days,
            "inactivity_risk_days": r_days,
            "long_inactive_days": l_days,
            "observed_gap_count": int(observed_gaps.size),
            "observed_gap_percentiles": gap_stats,
        },
        "summary": {
            "total_customers": len(records),
            "recently_active_count": counts["Recently Active"],
            "watchlist_count": counts["Watchlist"],
            "inactivity_risk_count": counts["Inactivity Risk"],
            "long_inactive_count": counts["Long Inactive"],
        },
        "excluded_missing_customer_id": excluded_missing_customer_id,
        "excluded_missing_dates": excluded_missing_dates,
        "warnings": warnings,
        "methodology": (
            "Rule-based inactivity indicators (not verified churn predictions). Thresholds reflect "
            f"{threshold_source.replace('_', ' ')} relative to reference_date {ref_ts.strftime('%Y-%m-%d')}. "
            "Risk score = min(100, (days_since / long_inactive_days) * 85 + (15 if order_count == 1 else 0))."
        ),
        "customers": filtered_records,
    }
