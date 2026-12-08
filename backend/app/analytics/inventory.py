"""Inventory snapshot indicators and reorder threshold watchlist analytics."""

from typing import Any

import pandas as pd

from app.analytics.formatting import safe_int, safe_round
from app.analytics.preparation import validate_required_columns

INVENTORY_REQUIRED_COLUMNS: tuple[str, ...] = (
    "product_id",
    "product_name",
    "category",
    "order_id",
    "order_date",
    "stock_on_hand_at_order",
    "reorder_level",
    "quantity",
    "revenue_inr",
)

INVENTORY_METHODOLOGY_NOTE = (
    "Inventory metrics use the latest recorded transaction snapshot per product_id ordered by "
    "order_date (breaking same-date ties deterministically by order_id and row order). Because "
    "stock_on_hand_at_order is an illustrative point-in-time snapshot without replenishment logs, "
    "inventory turnover, days on hand, and stockout dates are intentionally not estimated."
)


def _classify_stock_status(stock: float | None, reorder: float | None) -> str:
    if stock is None or reorder is None:
        return "unknown_snapshot"
    if stock <= 0:
        return "out_of_stock_snapshot"
    if stock <= reorder:
        return "at_or_below_reorder"
    if reorder > 0 and stock <= reorder * 1.25:
        return "near_reorder_buffer"
    return "healthy_snapshot"


def _extract_product_snapshots(df: pd.DataFrame) -> tuple[list[dict[str, Any]], dict[str, int]]:
    validate_required_columns(df, INVENTORY_REQUIRED_COLUMNS, "inventory analytics")

    missing_product_records = int(df["product_id"].isna().sum())
    missing_stock_records = int(df["stock_on_hand_at_order"].isna().sum())
    missing_reorder_records = int(df["reorder_level"].isna().sum())

    work = df.dropna(subset=["product_id"]).copy()
    if work.empty:
        return [], {
            "missing_product_records": missing_product_records,
            "missing_stock_records": missing_stock_records,
            "missing_reorder_records": missing_reorder_records,
            "same_date_tie_products": 0,
            "same_date_tie_rows": 0,
        }

    work["_row_idx"] = range(len(work))
    product_stats = work.groupby("product_id", dropna=False).agg(
        total_units_sold=("quantity", "sum"),
        total_revenue=("revenue_inr", "sum"),
        order_count=("order_id", "nunique"),
    )

    dated = work.dropna(subset=["order_date"]).copy()
    same_date_tie_products = 0
    same_date_tie_rows = 0

    if not dated.empty:
        max_dates = dated.groupby("product_id")["order_date"].transform("max")
        latest_date_rows = dated[dated["order_date"] == max_dates]
        tie_counts = latest_date_rows.groupby("product_id").size()
        tied = tie_counts[tie_counts > 1]
        same_date_tie_products = len(tied)
        same_date_tie_rows = int(tied.sum()) if not tied.empty else 0

    work["_has_date"] = work["order_date"].notna().astype(int)
    work["_order_id_sort"] = work["order_id"].fillna("").astype(str)
    work_sorted = work.sort_values(
        by=["product_id", "_has_date", "order_date", "_order_id_sort", "_row_idx"],
        ascending=[True, True, True, True, True],
        na_position="first",
    )
    latest_rows = work_sorted.groupby("product_id", as_index=False).tail(1)

    snapshots: list[dict[str, Any]] = []
    for _, row in latest_rows.iterrows():
        pid = str(row["product_id"])
        stock_val = (
            safe_int(row["stock_on_hand_at_order"])
            if pd.notna(row["stock_on_hand_at_order"])
            else None
        )
        reorder_val = safe_int(row["reorder_level"]) if pd.notna(row["reorder_level"]) else None
        status = _classify_stock_status(
            float(stock_val) if stock_val is not None else None,
            float(reorder_val) if reorder_val is not None else None,
        )
        gap = (reorder_val - stock_val) if (stock_val is not None and reorder_val is not None) else None
        stats = product_stats.loc[row["product_id"]]

        snapshots.append(
            {
                "product_id": pid,
                "product_name": str(row["product_name"]) if pd.notna(row["product_name"]) else pid,
                "category": str(row["category"]) if pd.notna(row["category"]) else None,
                "snapshot_order_id": str(row["order_id"]) if pd.notna(row["order_id"]) else None,
                "snapshot_order_date": (
                    row["order_date"].strftime("%Y-%m-%d") if pd.notna(row["order_date"]) else None
                ),
                "stock_on_hand_at_order": stock_val,
                "reorder_level": reorder_val,
                "stock_gap_to_reorder": gap,
                "snapshot_status": status,
                "units_sold_in_scope": safe_int(stats["total_units_sold"]),
                "revenue_in_scope": safe_round(stats["total_revenue"], 2),
                "orders_in_scope": safe_int(stats["order_count"]),
            }
        )

    snapshots.sort(key=lambda item: (-item["revenue_in_scope"], item["product_id"]))
    meta = {
        "missing_product_records": missing_product_records,
        "missing_stock_records": missing_stock_records,
        "missing_reorder_records": missing_reorder_records,
        "same_date_tie_products": same_date_tie_products,
        "same_date_tie_rows": same_date_tie_rows,
    }
    return snapshots, meta


def compute_inventory_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute illustrative snapshot inventory metrics across tracked products."""
    snapshots, meta = _extract_product_snapshots(df)

    out_of_stock = sum(1 for s in snapshots if s["snapshot_status"] == "out_of_stock_snapshot")
    below_reorder = sum(1 for s in snapshots if s["snapshot_status"] == "at_or_below_reorder")
    near_reorder = sum(1 for s in snapshots if s["snapshot_status"] == "near_reorder_buffer")
    healthy = sum(1 for s in snapshots if s["snapshot_status"] == "healthy_snapshot")
    unknown = sum(1 for s in snapshots if s["snapshot_status"] == "unknown_snapshot")

    known_stock_values = [
        s["stock_on_hand_at_order"] for s in snapshots if s["stock_on_hand_at_order"] is not None
    ]
    total_snapshot_units = int(sum(known_stock_values))

    valid_dates = [s["snapshot_order_date"] for s in snapshots if s["snapshot_order_date"]]
    latest_snapshot_date = max(valid_dates) if valid_dates else None

    return {
        "products_tracked": len(snapshots),
        "out_of_stock_count": out_of_stock,
        "below_reorder_count": below_reorder,
        "near_reorder_count": near_reorder,
        "healthy_count": healthy,
        "unknown_snapshot_count": unknown,
        "total_snapshot_units": total_snapshot_units,
        "latest_snapshot_date": latest_snapshot_date,
        "same_date_tie_products": meta["same_date_tie_products"],
        "same_date_tie_rows": meta["same_date_tie_rows"],
        "missing_stock_records": meta["missing_stock_records"],
        "missing_reorder_records": meta["missing_reorder_records"],
        "methodology": INVENTORY_METHODOLOGY_NOTE,
        "snapshots": snapshots,
    }


def compute_reorder_alerts(
    df: pd.DataFrame, *, include_near_reorder: bool = True
) -> dict[str, Any]:
    """Identify products whose latest transaction snapshot is at, below, or near reorder_level."""
    snapshots, meta = _extract_product_snapshots(df)
    target_statuses = {"out_of_stock_snapshot", "at_or_below_reorder"}
    if include_near_reorder:
        target_statuses.add("near_reorder_buffer")

    severity_rank = {
        "out_of_stock_snapshot": 0,
        "at_or_below_reorder": 1,
        "near_reorder_buffer": 2,
    }

    alerts = [s for s in snapshots if s["snapshot_status"] in target_statuses]
    alerts.sort(
        key=lambda item: (
            severity_rank.get(item["snapshot_status"], 9),
            -(item["stock_gap_to_reorder"] if item["stock_gap_to_reorder"] is not None else -999999),
            -item["revenue_in_scope"],
            item["product_id"],
        )
    )

    return {
        "alert_count": len(alerts),
        "out_of_stock_count": sum(
            1 for a in alerts if a["snapshot_status"] == "out_of_stock_snapshot"
        ),
        "below_reorder_count": sum(
            1 for a in alerts if a["snapshot_status"] == "at_or_below_reorder"
        ),
        "near_reorder_count": sum(
            1 for a in alerts if a["snapshot_status"] == "near_reorder_buffer"
        ),
        "same_date_tie_products": meta["same_date_tie_products"],
        "missing_stock_records": meta["missing_stock_records"],
        "methodology": INVENTORY_METHODOLOGY_NOTE,
        "alerts": alerts,
    }
