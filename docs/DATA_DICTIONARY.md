# Data Dictionary — Sample Retail Dataset

## Overview

This document defines the schema, semantics, validation rules, and known limitations of the bundled synthetic Indian retail dataset (`sample_data/profitpilot_retail_business.csv`).

- **Currency**: Indian Rupee (`INR`)
- **Row Count**: `1,500` transaction rows
- **Column Count**: `29` columns
- **Date Range**: `2025-01-01` to `2025-12-31`
- **Cardinality**: `1,500` unique orders, `250` customers, `12` products, `15` employees, `6` categories, `5` regions, `3` sales channels

---

## Columns (29)

| # | Column Name | Inferred Type | Nullable / Observed Missing | Semantics & Rules |
|---|-------------|---------------|-----------------------------|-------------------|
| 1 | `order_id` | string | Non-null (`0` missing) | Unique transaction identifier (`ORD00001`–`ORD01500`) |
| 2 | `order_date` | date | Non-null (`0` missing) | ISO date `YYYY-MM-DD` within `2025-01-01`..`2025-12-31` |
| 3 | `customer_id` | string | Non-null (`0` missing) | Customer identifier (`250` distinct) |
| 4 | `customer_segment` | string | Non-null (`0` missing) | Customer segment classification |
| 5 | `product_id` | string | Non-null (`0` missing) | Product SKU identifier (`12` distinct) |
| 6 | `product_name` | string | Non-null (`0` missing) | Product display name |
| 7 | `category` | string | Non-null (`0` missing) | Product category (`6` distinct) |
| 8 | `region` | string | Non-null (`0` missing) | Geographic region (`5` distinct) |
| 9 | `city` | string | Nullable (`8` missing) | City name; blank cells remain visible in quality reports |
| 10 | `sales_channel` | string | Non-null (`0` missing) | `Online`, `Marketplace`, or `In-Store` |
| 11 | `quantity` | integer | Non-null (`0` missing) | Units ordered (`>= 1`) |
| 12 | `unit_price_inr` | float | Non-null (`0` missing) | Selling price per unit in INR (`>= 0`) |
| 13 | `discount_pct` | float | Non-null (`0` missing) | Percentage discount (`0.0` to `100.0`) |
| 14 | `discount_amount_inr` | float | Non-null (`0` missing) | Discount currency value in INR (`>= 0`) |
| 15 | `revenue_inr` | float | Non-null (`0` missing) | `quantity * unit_price_inr - discount_amount_inr` |
| 16 | `unit_cost_inr` | float | Non-null (`0` missing) | Unit cost in INR (`>= 0`) |
| 17 | `cogs_inr` | float | Non-null (`0` missing) | `quantity * unit_cost_inr` |
| 18 | `gross_profit_inr` | float | Non-null (`0` missing) | `revenue_inr - cogs_inr` |
| 19 | `shipping_cost_inr` | float | Non-null (`0` missing) | Order shipping cost in INR (`>= 0`) |
| 20 | `operating_expense_inr` | float | Non-null (`0` missing) | Allocated operating expense in INR (`>= 0`) |
| 21 | `net_profit_inr` | float | Non-null (`0` missing) | `gross_profit_inr - shipping_cost_inr - operating_expense_inr` |
| 22 | `payment_method` | string | Non-null (`0` missing) | Payment instrument used |
| 23 | `marketing_campaign` | string | Nullable (`6` blank; `684` `"None"`) | **Important**: Literal `"None"` is a valid no-campaign category and must not be coerced to `NaN` |
| 24 | `employee_id` | string | Non-null (`0` missing) | Sales employee identifier (`15` distinct) |
| 25 | `employee_name` | string | Non-null (`0` missing) | Employee display label |
| 26 | `employee_hours_for_order` | float | Nullable (`5` missing) | Simulated order-hour allocation (`>= 0`) |
| 27 | `employee_monthly_sales_target_inr` | float | Non-null (`0` missing) | Transaction-level target attribute; **do not sum** across rows as monthly target |
| 28 | `stock_on_hand_at_order` | integer | Non-null (`0` missing) | Illustrative point-in-time stock snapshot (`>= 0`) |
| 29 | `reorder_level` | integer | Non-null (`0` missing) | Reorder threshold level (`>= 0`) |

---

## Parsing & Data Integrity Rules

1. **NA Handling**: CSV files are read with `keep_default_na=False` so empty cells (`""`) are tracked as missing while literal `"None"` in `marketing_campaign` (`684` rows) is preserved.
2. **No Silent Imputation**: Missing `city` (`8`), blank `marketing_campaign` (`6`), and blank `employee_hours_for_order` (`5`) are never coerced to `0` or deleted.
3. **Dynamic Integrity Totals** (verified against `sample_data/profitpilot_retail_business.csv`):
   - Revenue: `₹34,85,772.60`
   - COGS: `₹19,11,525.00`
   - Gross Profit: `₹15,74,247.60`
   - Shipping Cost: `₹70,192.72`
   - Operating Expenses: `₹59,978.28`
   - Net Profit: `₹14,44,076.60`
   - Discount Amount: `₹3,07,640.40`


---

## Phase 5 Analytics Field & Metric Semantics

- **Core Financial Formulas**:
  - `Gross Profit = sum(revenue_inr) - sum(cogs_inr)`
  - `Net Profit = Gross Profit - sum(shipping_cost_inr) - sum(operating_expense_inr)`
  - `Gross Margin % = Gross Profit / Revenue * 100`
  - `Net Margin % = Net Profit / Revenue * 100`
  - `Average Order Value = Revenue / count(distinct order_id)`
- **Data Integrity Rules**:
  - `marketing_campaign = "None"` represents orders with no campaign (`684` rows in sample CSV) and is never collapsed into null/blank (`6` missing rows).
  - Missing `city`, `employee_hours_for_order`, and stock fields remain `pd.NA` / `None` and are reported explicitly (`missing_city_records`, `missing_hours_records`, `unknown_snapshot`).
  - `employee_monthly_sales_target_inr` is a transaction-level field and excluded from summation.
  - `stock_on_hand_at_order` is evaluated solely as latest transaction snapshot per `product_id` (no fabricated turnover/DOH/stockout forecasts).
