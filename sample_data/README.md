# Sample Data

This directory contains the primary synthetic Indian retail business dataset used for Phase 1 foundation validation and future ProfitPilot AI modules.

## Dataset: `profitpilot_retail_business.csv`

- **Domain**: Synthetic Indian retail business (INR currency)
- **Date Range**: 2025-01-01 to 2025-12-31
- **Expected Volume**: 1,500 rows × 29 columns
- **Entities**:
  - 1,500 unique orders (`order_id`)
  - 250 unique customers (`customer_id`)
  - 12 unique products (`product_id`)
  - 15 unique employees (`employee_id`)
  - 6 product categories (`category`)
  - 5 regions (`region`)
  - 3 sales channels (`sales_channel`)

## Important Handling Notes

- **Do not modify** `profitpilot_retail_business.csv` directly; all ingestion and validation routines must treat it as read-only.
- **`marketing_campaign` `"None"`**: The literal string `"None"` represents orders with no active marketing campaign and must be preserved as a valid category (not coerced to `NaN` / null).
- **Known Missing Values**: The source CSV intentionally contains a small number of blank fields in `city`, `marketing_campaign`, and `employee_hours_for_order` so validation and quality checks can surface them accurately.
- **Provenance**: Preserved verbatim from the Phase 0 repository dataset (`data/profitpilot_retail_business.csv`).
