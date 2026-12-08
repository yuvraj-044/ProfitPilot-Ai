"""Centralized analytics filter options extraction, validation, and application."""

from dataclasses import asdict, dataclass
from datetime import date

import pandas as pd


class InvalidFilterError(ValueError):
    """Raised when caller supplies invalid date range or unrecognized filter values."""


@dataclass
class AnalyticsFilterParams:
    """Validated filter specification applied across analytics endpoints."""

    start_date: date | None = None
    end_date: date | None = None
    region: str | None = None
    city: str | None = None
    category: str | None = None
    product: str | None = None
    sales_channel: str | None = None
    customer_segment: str | None = None
    payment_method: str | None = None
    marketing_campaign: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        """Serialize filters to JSON-compatible dictionary."""
        raw = asdict(self)
        raw["start_date"] = self.start_date.isoformat() if self.start_date else None
        raw["end_date"] = self.end_date.isoformat() if self.end_date else None
        return raw

    def has_any(self) -> bool:
        """Return True if at least one filter criterion is active."""
        return any(
            v is not None and v != ""
            for v in (
                self.start_date,
                self.end_date,
                self.region,
                self.city,
                self.category,
                self.product,
                self.sales_channel,
                self.customer_segment,
                self.payment_method,
                self.marketing_campaign,
            )
        )


def _distinct_non_null(df: pd.DataFrame, col: str) -> list[str]:
    if col not in df.columns:
        return []
    series = df[col].dropna().astype(str).str.strip()
    values = sorted({v for v in series.tolist() if v != ""})
    return values


def extract_filter_options(df: pd.DataFrame) -> dict[str, object]:
    """Extract valid filter choices and date bounds from the prepared dataset."""
    products: list[dict[str, str]] = []
    if "product_id" in df.columns and "product_name" in df.columns:
        prod_df = (
            df[["product_id", "product_name"]]
            .dropna()
            .drop_duplicates()
            .sort_values(["product_name", "product_id"])
        )
        products = [
            {
                "product_id": str(row["product_id"]),
                "product_name": str(row["product_name"]),
            }
            for _, row in prod_df.iterrows()
        ]
    elif "product_name" in df.columns:
        products = [
            {"product_id": name, "product_name": name}
            for name in _distinct_non_null(df, "product_name")
        ]

    min_date: str | None = None
    max_date: str | None = None
    if "order_date" in df.columns:
        valid_dates = df["order_date"].dropna()
        if not valid_dates.empty:
            min_date = valid_dates.min().strftime("%Y-%m-%d")
            max_date = valid_dates.max().strftime("%Y-%m-%d")

    return {
        "date_bounds": {"min_date": min_date, "max_date": max_date},
        "regions": _distinct_non_null(df, "region"),
        "cities": _distinct_non_null(df, "city"),
        "categories": _distinct_non_null(df, "category"),
        "products": products,
        "sales_channels": _distinct_non_null(df, "sales_channel"),
        "customer_segments": _distinct_non_null(df, "customer_segment"),
        "payment_methods": _distinct_non_null(df, "payment_method"),
        "marketing_campaigns": _distinct_non_null(df, "marketing_campaign"),
    }


def validate_and_apply_filters(
    df: pd.DataFrame,
    filters: AnalyticsFilterParams,
) -> tuple[pd.DataFrame, dict[str, str | None], list[str]]:
    """Validate filter parameters against dataset domain and apply them consistently."""
    if (
        filters.start_date is not None
        and filters.end_date is not None
        and filters.start_date > filters.end_date
    ):
        raise InvalidFilterError(
            f"start_date ({filters.start_date}) cannot be after end_date ({filters.end_date})."
        )

    options = extract_filter_options(df)
    warnings: list[str] = []

    simple_filters: list[tuple[str, str | None, str]] = [
        ("region", filters.region, "regions"),
        ("city", filters.city, "cities"),
        ("category", filters.category, "categories"),
        ("sales_channel", filters.sales_channel, "sales_channels"),
        ("customer_segment", filters.customer_segment, "customer_segments"),
        ("payment_method", filters.payment_method, "payment_methods"),
        ("marketing_campaign", filters.marketing_campaign, "marketing_campaigns"),
    ]

    mask = pd.Series(True, index=df.index)

    for col, raw_val, option_key in simple_filters:
        if raw_val is None or raw_val.strip() == "":
            continue
        cleaned = raw_val.strip()
        if col not in df.columns:
            raise InvalidFilterError(
                f"Cannot filter by '{col}': column is not present in the active dataset."
            )
        valid_values = options.get(option_key, [])
        if isinstance(valid_values, list) and cleaned not in valid_values:
            raise InvalidFilterError(
                f"Invalid filter value '{cleaned}' for '{col}'."
            )
        mask &= df[col].fillna("").astype(str) == cleaned

    if filters.product is not None and filters.product.strip() != "":
        prod_val = filters.product.strip()
        if "product_id" not in df.columns and "product_name" not in df.columns:
            raise InvalidFilterError(
                "Cannot filter by 'product': product columns are not present in active dataset."
            )
        product_rows = options.get("products", [])
        valid_ids = {
            p["product_id"] for p in product_rows if isinstance(p, dict)
        }
        valid_names = {
            p["product_name"] for p in product_rows if isinstance(p, dict)
        }
        if prod_val not in valid_ids and prod_val not in valid_names:
            raise InvalidFilterError(
                f"Invalid filter value '{prod_val}' for 'product'."
            )
        prod_mask = pd.Series(False, index=df.index)
        if "product_id" in df.columns:
            prod_mask |= df["product_id"].fillna("").astype(str) == prod_val
        if "product_name" in df.columns:
            prod_mask |= df["product_name"].fillna("").astype(str) == prod_val
        mask &= prod_mask

    if filters.start_date is not None or filters.end_date is not None:
        if "order_date" not in df.columns:
            raise InvalidFilterError(
                "Cannot apply date filters: 'order_date' column is not present in active dataset."
            )
        valid_date_mask = df["order_date"].notna()
        excluded_for_missing_date = int((mask & ~valid_date_mask).sum())
        if excluded_for_missing_date > 0:
            warnings.append(
                f"Excluded {excluded_for_missing_date} row(s) with missing/invalid order_date while filtering by date range."
            )
        mask &= valid_date_mask
        if filters.start_date is not None:
            mask &= df["order_date"] >= pd.Timestamp(filters.start_date)
        if filters.end_date is not None:
            mask &= df["order_date"] <= pd.Timestamp(filters.end_date)

    filtered = df.loc[mask].copy()
    if filtered.empty:
        warnings.append("No records match the currently applied filters.")

    return filtered, filters.to_dict(), warnings
