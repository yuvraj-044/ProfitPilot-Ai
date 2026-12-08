# Database Schema

## Overview

SQLite for MVP with PostgreSQL-compatible design. All tables use UUID primary keys (stored as TEXT), timestamps with timezone, and JSON columns for flexible metadata. Alembic manages migrations from day one.

```mermaid
erDiagram
    WORKSPACE ||--o{ DATASET : contains
    WORKSPACE ||--o{ INGESTION_RECORD : has
    WORKSPACE ||--o{ KPI_SNAPSHOT : tracks
    WORKSPACE ||--o{ ACTION : manages
    WORKSPACE ||--o{ SCENARIO : simulates
    WORKSPACE ||--o{ CONVERSATION_SESSION : hosts
    
    DATASET ||--o{ INGESTION_RECORD : sourced_from
    INGESTION_RECORD ||--o{ DATA_QUALITY_ISSUE : reports
    
    CONVERSATION_SESSION ||--o{ CONVERSATION_TURN : contains
    CONVERSATION_TURN ||--o{ AGENT_RESPONSE : generates
    
    ACTION }|--|| USER_ROLE : assigned_to
```

---

## Core Tables

### 1. Workspace (Singleton in MVP)

```sql
CREATE TABLE workspace (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    name TEXT NOT NULL DEFAULT 'Default Workspace',
    description TEXT,
    settings_json TEXT NOT NULL DEFAULT '{}',  -- JSON: churn_window_days, discount_threshold, etc.
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    updated_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

-- Single row constraint for MVP
CREATE TRIGGER workspace_singleton_insert
BEFORE INSERT ON workspace
WHEN (SELECT COUNT(*) FROM workspace) >= 1
BEGIN
    SELECT RAISE(ABORT, 'Only one workspace allowed in MVP');
END;
```

**Settings JSON Schema**:
```json
{
  "churn_window_days": 90,
  "discount_threshold_pct": 20,
  "margin_erosion_threshold_pp": 5,
  "dead_stock_days": 90,
  "slow_mover_turns": 2,
  "stockout_service_level": 0.95,
  "carrying_cost_pct": 0.25,
  "ltv_horizon_months": 24,
  "forecast_horizon_months": 12,
  "currency": "USD",
  "timezone": "UTC"
}
```

---

### 2. Datasets (Canonical Types)

```sql
CREATE TABLE dataset (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    type TEXT NOT NULL CHECK (type IN ('sales', 'customers', 'inventory', 'workforce', 'finance')),
    name TEXT NOT NULL,
    description TEXT,
    row_count INTEGER NOT NULL DEFAULT 0,
    column_mapping_json TEXT NOT NULL DEFAULT '{}',  -- source_col -> canonical_field
    date_range_start DATE,
    date_range_end DATE,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived', 'superseded')),
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    updated_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    
    UNIQUE(workspace_id, type, name)
);

CREATE INDEX idx_dataset_workspace_type ON dataset(workspace_id, type);
```

---

### 3. Ingestion Records (Audit Trail)

```sql
CREATE TABLE ingestion_record (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    dataset_id TEXT NOT NULL REFERENCES dataset(id),
    original_filename TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    file_hash TEXT NOT NULL,  -- SHA256 for deduplication
    rows_total INTEGER NOT NULL,
    rows_valid INTEGER NOT NULL,
    rows_rejected INTEGER NOT NULL,
    quality_score REAL NOT NULL,  -- 0.0 - 1.0
    status TEXT NOT NULL DEFAULT 'completed' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    error_message TEXT,
    processing_duration_ms INTEGER,
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_ingestion_dataset ON ingestion_record(dataset_id);
CREATE INDEX idx_ingestion_workspace_created ON ingestion_record(workspace_id, created_at DESC);
```

---

### 4. Data Quality Issues

```sql
CREATE TABLE data_quality_issue (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    ingestion_record_id TEXT NOT NULL REFERENCES ingestion_record(id),
    row_number INTEGER NOT NULL,
    column_name TEXT,
    issue_type TEXT NOT NULL CHECK (issue_type IN (
        'missing_required', 'type_mismatch', 'out_of_range', 
        'duplicate_key', 'invalid_format', 'referential_integrity'
    )),
    severity TEXT NOT NULL DEFAULT 'error' CHECK (severity IN ('warning', 'error')),
    message TEXT NOT NULL,
    raw_value TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_dqi_ingestion ON data_quality_issue(ingestion_record_id);
CREATE INDEX idx_dqi_type ON data_quality_issue(issue_type);
```

---

### 5. Normalized Data Tables (Per Dataset Type)

#### Sales Transactions

```sql
CREATE TABLE sales_transaction (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    dataset_id TEXT NOT NULL REFERENCES dataset(id),
    ingestion_record_id TEXT NOT NULL REFERENCES ingestion_record(id),
    
    -- Canonical fields
    transaction_date DATE NOT NULL,
    transaction_id TEXT NOT NULL,
    customer_id TEXT,
    product_id TEXT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(12,4) NOT NULL CHECK (unit_price >= 0),
    discount_pct DECIMAL(5,2) NOT NULL DEFAULT 0 CHECK (discount_pct >= 0 AND discount_pct <= 100),
    channel TEXT,
    sales_rep_id TEXT,
    
    -- Computed
    gross_revenue DECIMAL(12,4) GENERATED ALWAYS AS (quantity * unit_price) STORED,
    discount_amount DECIMAL(12,4) GENERATED ALWAYS AS (quantity * unit_price * discount_pct / 100) STORED,
    net_revenue DECIMAL(12,4) GENERATED ALWAYS AS (quantity * unit_price * (1 - discount_pct / 100)) STORED,
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_sales_workspace_date ON sales_transaction(workspace_id, transaction_date);
CREATE INDEX idx_sales_customer ON sales_transaction(workspace_id, customer_id);
CREATE INDEX idx_sales_product ON sales_transaction(workspace_id, product_id);
CREATE INDEX idx_sales_rep ON sales_transaction(workspace_id, sales_rep_id);
CREATE INDEX idx_sales_channel ON sales_transaction(workspace_id, channel);
```

#### Customers

```sql
CREATE TABLE customer (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    dataset_id TEXT NOT NULL REFERENCES dataset(id),
    ingestion_record_id TEXT NOT NULL REFERENCES ingestion_record(id),
    
    customer_id TEXT NOT NULL UNIQUE,
    name TEXT,
    email TEXT,
    phone TEXT,
    company TEXT,
    industry TEXT,
    segment TEXT,
    acquired_date DATE,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'churned', 'prospect')),
    
    -- Computed (updated by batch jobs)
    ltv DECIMAL(12,2),
    cac DECIMAL(12,2),
    churn_risk_score INTEGER,  -- 0-100
    rfm_segment TEXT,
    last_purchase_date DATE,
    total_orders INTEGER DEFAULT 0,
    total_revenue DECIMAL(12,2) DEFAULT 0,
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    updated_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_customer_workspace_status ON customer(workspace_id, status);
CREATE INDEX idx_customer_rfm ON customer(workspace_id, rfm_segment);
CREATE INDEX idx_customer_churn_risk ON customer(workspace_id, churn_risk_score DESC);
```

#### Inventory

```sql
CREATE TABLE inventory_item (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    dataset_id TEXT NOT NULL REFERENCES dataset(id),
    ingestion_record_id TEXT NOT NULL REFERENCES ingestion_record(id),
    
    product_id TEXT NOT NULL UNIQUE,
    sku TEXT,
    name TEXT NOT NULL,
    category TEXT,
    unit_cost DECIMAL(12,4) NOT NULL CHECK (unit_cost >= 0),
    unit_price DECIMAL(12,4) NOT NULL CHECK (unit_price >= 0),
    current_stock INTEGER NOT NULL DEFAULT 0 CHECK (current_stock >= 0),
    reorder_point INTEGER,
    lead_time_days INTEGER,
    supplier_id TEXT,
    
    -- Computed
    gross_margin_pct DECIMAL(5,2) GENERATED ALWAYS AS (
        CASE WHEN unit_price > 0 THEN (unit_price - unit_cost) / unit_price * 100 ELSE 0 END
    ) STORED,
    margin_per_unit DECIMAL(12,4) GENERATED ALWAYS AS (unit_price - unit_cost) STORED,
    inventory_value DECIMAL(12,2) GENERATED ALWAYS AS (current_stock * unit_cost) STORED,
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    updated_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_inventory_workspace_category ON inventory_item(workspace_id, category);
CREATE INDEX idx_inventory_stock_level ON inventory_item(workspace_id, current_stock);
```

#### Workforce

```sql
CREATE TABLE workforce_record (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    dataset_id TEXT NOT NULL REFERENCES dataset(id),
    ingestion_record_id TEXT NOT NULL REFERENCES ingestion_record(id),
    
    employee_id TEXT NOT NULL,
    name TEXT,
    role TEXT,
    department TEXT,
    hire_date DATE,
    hourly_rate DECIMAL(8,2) CHECK (hourly_rate >= 0),
    record_date DATE NOT NULL,
    hours_worked DECIMAL(5,2) NOT NULL CHECK (hours_worked >= 0),
    tasks_completed INTEGER DEFAULT 0,
    overtime_hours DECIMAL(5,2) GENERATED ALWAYS AS (
        CASE WHEN hours_worked > 8 THEN hours_worked - 8 ELSE 0 END
    ) STORED,
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_workforce_employee_date ON workforce_record(workspace_id, employee_id, record_date);
CREATE INDEX idx_workforce_dept_date ON workforce_record(workspace_id, department, record_date);
```

#### Finance

```sql
CREATE TABLE finance_entry (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    dataset_id TEXT NOT NULL REFERENCES dataset(id),
    ingestion_record_id TEXT NOT NULL REFERENCES ingestion_record(id),
    
    entry_date DATE NOT NULL,
    account TEXT NOT NULL,
    category TEXT NOT NULL,
    subcategory TEXT,
    amount DECIMAL(14,2) NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('revenue', 'expense')),
    description TEXT,
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_finance_workspace_date ON finance_entry(workspace_id, entry_date);
CREATE INDEX idx_finance_category ON finance_entry(workspace_id, category, type);
```

---

### 6. KPI Snapshots (Materialized Views for Dashboard)

```sql
CREATE TABLE kpi_snapshot (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    snapshot_date DATE NOT NULL,
    granularity TEXT NOT NULL CHECK (granularity IN ('daily', 'weekly', 'monthly')),
    
    -- Revenue KPIs
    revenue DECIMAL(14,2),
    gross_profit DECIMAL(14,2),
    gross_margin_pct DECIMAL(5,2),
    net_profit DECIMAL(14,2),
    net_margin_pct DECIMAL(5,2),
    
    -- Growth
    revenue_growth_pct DECIMAL(5,2),
    profit_growth_pct DECIMAL(5,2),
    
    -- Customer
    total_customers INTEGER,
    new_customers INTEGER,
    churned_customers INTEGER,
    churn_rate_pct DECIMAL(5,2),
    avg_ltv DECIMAL(12,2),
    avg_cac DECIMAL(12,2),
    
    -- Inventory
    inventory_turns DECIMAL(6,2),
    dead_stock_value DECIMAL(12,2),
    stockout_risk_count INTEGER,
    
    -- Workforce
    labor_cost_pct_revenue DECIMAL(5,2),
    revenue_per_employee DECIMAL(12,2),
    overtime_pct DECIMAL(5,2),
    
    -- Metadata
    calculation_version TEXT NOT NULL DEFAULT '1.0',
    computed_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    
    UNIQUE(workspace_id, snapshot_date, granularity)
);

CREATE INDEX idx_kpi_workspace_date ON kpi_snapshot(workspace_id, snapshot_date DESC);
```

---

### 7. Business Actions

```sql
CREATE TABLE action (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    
    title TEXT NOT NULL,
    description TEXT,
    source_insight_id TEXT,  -- Links to agent finding
    source_insight_type TEXT,  -- 'leak', 'churn_risk', 'stockout', 'forecast_gap', etc.
    
    owner_role TEXT NOT NULL,  -- Free text in MVP: "Sales Manager", "Inventory Lead"
    owner_name TEXT,
    
    priority INTEGER NOT NULL DEFAULT 1 CHECK (priority BETWEEN 0 AND 3),  -- 0=P0, 3=P3
    status TEXT NOT NULL DEFAULT 'proposed' CHECK (status IN (
        'proposed', 'approved', 'in_progress', 'complete', 'verified', 'cancelled'
    )),
    
    due_date DATE,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    verified_at TIMESTAMP,
    
    success_metric TEXT,  -- e.g., "Reduce discount rate from 18% to 12%"
    target_value DECIMAL(12,2),
    baseline_value DECIMAL(12,2),
    actual_value DECIMAL(12,2),
    
    estimated_impact_usd DECIMAL(12,2),
    effort_level TEXT CHECK (effort_level IN ('low', 'medium', 'high')),
    time_to_value_days INTEGER,
    
    tags_json TEXT DEFAULT '[]',  -- JSON array
    notes TEXT,
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    updated_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_action_workspace_status ON action(workspace_id, status);
CREATE INDEX idx_action_owner ON action(workspace_id, owner_role);
CREATE INDEX idx_action_due ON action(workspace_id, due_date) WHERE status IN ('approved', 'in_progress');
CREATE INDEX idx_action_source ON action(source_insight_id);
```

---

### 8. Action Progress Log

```sql
CREATE TABLE action_progress (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    action_id TEXT NOT NULL REFERENCES action(id) ON DELETE CASCADE,
    
    progress_pct INTEGER NOT NULL CHECK (progress_pct BETWEEN 0 AND 100),
    status TEXT NOT NULL CHECK (status IN ('not_started', 'in_progress', 'blocked', 'complete')),
    blocker_description TEXT,
    notes TEXT,
    
    recorded_by TEXT,
    recorded_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_action_progress_action ON action_progress(action_id, recorded_at DESC);
```

---

### 9. Growth Simulator Scenarios

```sql
CREATE TABLE scenario (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    
    name TEXT NOT NULL,
    description TEXT,
    type TEXT NOT NULL CHECK (type IN ('revenue_growth', 'margin_improvement', 'cost_reduction', 'custom')),
    
    -- Input parameters (levers)
    parameters_json TEXT NOT NULL,  -- JSON: {price_pct: 5, volume_pct: -2, ...}
    
    -- Baseline snapshot reference
    baseline_kpi_snapshot_id TEXT REFERENCES kpi_snapshot(id),
    
    -- Results
    projected_revenue DECIMAL(14,2),
    projected_gross_profit DECIMAL(14,2),
    projected_net_profit DECIMAL(14,2),
    projected_cash_flow DECIMAL(14,2),
    runway_months DECIMAL(5,1),
    
    -- Comparison deltas
    revenue_delta_pct DECIMAL(5,2),
    profit_delta_pct DECIMAL(5,2),
    
    -- Monte Carlo (optional)
    monte_carlo_json TEXT,  -- {p10: ..., p50: ..., p90: ...}
    
    is_baseline BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    updated_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_scenario_workspace ON scenario(workspace_id, created_at DESC);
```

---

### 10. Conversation System

```sql
CREATE TABLE conversation_session (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    workspace_id TEXT NOT NULL REFERENCES workspace(id),
    
    title TEXT,
    context_summary TEXT,  -- Auto-generated summary
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    updated_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE conversation_turn (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    session_id TEXT NOT NULL REFERENCES conversation_session(id) ON DELETE CASCADE,
    
    user_message TEXT NOT NULL,
    workspace_context_json TEXT NOT NULL,  -- Serialized WorkspaceContext
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE agent_response (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    turn_id TEXT NOT NULL REFERENCES conversation_turn(id) ON DELETE CASCADE,
    
    agent_name TEXT NOT NULL,
    finding TEXT NOT NULL,
    summary TEXT,
    evidence_json TEXT NOT NULL,  -- Serialized Evidence[]
    confidence_score REAL NOT NULL,
    recommended_actions_json TEXT NOT NULL,  -- Serialized RecommendedAction[]
    citations_json TEXT NOT NULL,  -- Serialized string[]
    follow_up_questions_json TEXT DEFAULT '[]',
    data_quality_notes TEXT,
    
    model_used TEXT NOT NULL,  -- e.g., "llama-3.1-70b-versatile"
    tokens_input INTEGER,
    tokens_output INTEGER,
    latency_ms INTEGER,
    
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_conv_session ON conversation_turn(session_id, created_at);
CREATE INDEX idx_agent_response_turn ON agent_response(turn_id);
```

---

## Views for Common Queries

### Revenue Summary View

```sql
CREATE VIEW v_revenue_summary AS
SELECT 
    st.workspace_id,
    strftime('%Y-%m', st.transaction_date) as year_month,
    COUNT(DISTINCT st.transaction_id) as transaction_count,
    SUM(st.net_revenue) as total_revenue,
    SUM(st.gross_revenue) as gross_revenue,
    SUM(st.discount_amount) as total_discounts,
    AVG(st.discount_pct) as avg_discount_pct,
    COUNT(DISTINCT st.customer_id) as unique_customers,
    COUNT(DISTINCT st.product_id) as unique_products,
    SUM(st.net_revenue) / NULLIF(COUNT(DISTINCT st.transaction_id), 0) as avg_order_value
FROM sales_transaction st
GROUP BY st.workspace_id, strftime('%Y-%m', st.transaction_date);
```

### Customer Health View

```sql
CREATE VIEW v_customer_health AS
SELECT 
    c.workspace_id,
    c.customer_id,
    c.name,
    c.rfm_segment,
    c.churn_risk_score,
    c.ltv,
    c.total_revenue,
    c.last_purchase_date,
    julianday('now') - julianday(c.last_purchase_date) as days_since_last_purchase,
    CASE 
        WHEN c.churn_risk_score >= 70 AND c.ltv > (SELECT AVG(ltv) FROM customer WHERE workspace_id = c.workspace_id)
        THEN 'high_value_at_risk'
        WHEN c.churn_risk_score >= 70 THEN 'at_risk'
        WHEN c.rfm_segment IN ('Champions', 'Loyal Customers') THEN 'healthy'
        ELSE 'monitor'
    END as health_status
FROM customer c
WHERE c.status = 'active';
```

### Inventory Alerts View

```sql
CREATE VIEW v_inventory_alerts AS
SELECT 
    i.workspace_id,
    i.product_id,
    i.sku,
    i.name,
    i.category,
    i.current_stock,
    i.unit_price,
    i.unit_cost,
    i.gross_margin_pct,
    -- Daily velocity (last 30 days)
    COALESCE((
        SELECT SUM(st.quantity) / 30.0
        FROM sales_transaction st
        WHERE st.workspace_id = i.workspace_id
          AND st.product_id = i.product_id
          AND st.transaction_date >= date('now', '-30 days')
    ), 0) as daily_velocity,
    -- Days on hand
    CASE 
        WHEN daily_velocity > 0 THEN i.current_stock / daily_velocity
        ELSE NULL
    END as days_on_hand,
    -- Alert classification
    CASE
        WHEN i.current_stock = 0 THEN 'stockout'
        WHEN daily_velocity > 0 AND (i.current_stock / daily_velocity) < COALESCE(i.lead_time_days, 14) THEN 'stockout_risk'
        WHEN i.current_stock > 0 AND daily_velocity = 0 THEN 'dead_stock'
        WHEN daily_velocity > 0 AND (i.current_stock / daily_velocity) > 180 THEN 'overstock'
        ELSE 'ok'
    END as alert_level
FROM inventory_item i
WHERE i.workspace_id = (SELECT id FROM workspace LIMIT 1);
```

---

## Migration Strategy (Alembic)

### Initial Migration (001_initial.py)

```python
"""Initial schema"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    # All tables from above in dependency order
    op.create_table('workspace', ...)
    op.create_table('dataset', ...)
    op.create_table('ingestion_record', ...)
    op.create_table('data_quality_issue', ...)
    op.create_table('sales_transaction', ...)
    op.create_table('customer', ...)
    op.create_table('inventory_item', ...)
    op.create_table('workforce_record', ...)
    op.create_table('finance_entry', ...)
    op.create_table('kpi_snapshot', ...)
    op.create_table('action', ...)
    op.create_table('action_progress', ...)
    op.create_table('scenario', ...)
    op.create_table('conversation_session', ...)
    op.create_table('conversation_turn', ...)
    op.create_table('agent_response', ...)
    
    # Views
    op.execute(CREATE_VIEWS_SQL)

def downgrade():
    op.drop_table('agent_response')
    op.drop_table('conversation_turn')
    op.drop_table('conversation_session')
    # ... reverse order
```

### PostgreSQL Migration Notes

| SQLite | PostgreSQL | Notes |
|--------|------------|-------|
| `TEXT` UUID | `UUID` | Use `uuid_generate_v4()` |
| `TIMESTAMP` | `TIMESTAMPTZ` | Timezone-aware |
| `DECIMAL` | `NUMERIC` | Same |
| `GENERATED ALWAYS AS` | `GENERATED ALWAYS AS` | Supported in PG 12+ |
| `JSON` TEXT | `JSONB` | Indexable |
| `CHECK` constraints | Same | Supported |
| `sqlite_autoincrement` | `SERIAL` / `IDENTITY` | Different |

**Dialect Switch**:
```python
# SQLAlchemy 2.0 - just change URL
# SQLite: sqlite+aiosqlite:///data/profitpilot.db
# PostgreSQL: postgresql+asyncpg://user:pass@host:5432/profitpilot
```

---

## Data Retention & Archiving

| Table | Retention | Archive Strategy |
|-------|-----------|------------------|
| `sales_transaction` | 7 years | Partition by year; move to cold storage |
| `customer` | Indefinite | Soft delete (status='archived') |
| `inventory_item` | Current + 2 years history | Snapshot monthly |
| `workforce_record` | 3 years | Aggregate to monthly |
| `finance_entry` | 7 years | Partition by year |
| `kpi_snapshot` | Indefinite | Keep all |
| `action` | Indefinite | Keep all |
| `conversation_*` | 2 years | Auto-delete old sessions |
| `ingestion_record` | 2 years | Keep for audit |
| `data_quality_issue` | 1 year | Aggregate stats only |

---

## Seed Data for Development

```python
# seeds/demo_workspace.py
def seed_demo_workspace(session: Session):
    workspace = Workspace(
        id="ws_demo_001",
        name="ProfitPilot Demo",
        description="Synthetic retail business data for evaluation",
        settings_json=json.dumps(DEFAULT_SETTINGS)
    )
    session.add(workspace)
    
    # Create 5 datasets with ingestion records
    # Seed ~10k sales transactions, 2k customers, 500 products, etc.
    # Run calculation jobs to populate KPI snapshots
    # Create 10 demo actions
    # Create 3 demo scenarios
```

---

## Database Administration

### Backup (SQLite)

```bash
# Online backup (WAL mode supports concurrent reads)
sqlite3 profitpilot.db ".backup 'backups/profitpilot_$(date +%F).db'"

# Verify
sqlite3 backups/profitpilot_2026-12-08.db "PRAGMA integrity_check;"
```

### Vacuum & Analyze

```sql
-- Run weekly via cron
VACUUM;
ANALYZE;
```

### Monitoring Queries

```sql
-- Table sizes
SELECT name, 
       (SELECT COUNT(*) FROM name) as row_count,
       (SELECT SUM(pgsize) FROM dbstat WHERE name=name) / 1024.0 / 1024.0 as size_mb
FROM sqlite_master WHERE type='table';

-- Index usage
EXPLAIN QUERY PLAN SELECT * FROM sales_transaction WHERE workspace_id=? AND transaction_date>=?;
```


---

## Phase 4 Implemented Table (`datasets`)

The active SQLite schema in `backend/app/models/dataset.py` implements the `datasets` metadata table for both the bundled sample dataset and user-uploaded CSV files:

```sql
CREATE TABLE datasets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL UNIQUE,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    file_size INTEGER NOT NULL DEFAULT 0 CHECK (file_size >= 0),
    file_type VARCHAR(32) NOT NULL DEFAULT 'csv',
    row_count INTEGER NOT NULL DEFAULT 0 CHECK (row_count >= 0),
    column_count INTEGER NOT NULL DEFAULT 0 CHECK (column_count >= 0),
    status VARCHAR(32) NOT NULL DEFAULT 'ready'
        CHECK (status IN ('ready', 'registered', 'uploaded', 'validated', 'invalid', 'error', 'archived')),
    validation_status VARCHAR(32) NOT NULL DEFAULT 'pending'
        CHECK (validation_status IN ('pending', 'passed', 'passed_with_warnings', 'failed')),
    dataset_type VARCHAR(64) NOT NULL DEFAULT 'generic_csv',
    is_active BOOLEAN NOT NULL DEFAULT 0,
    is_sample_dataset BOOLEAN NOT NULL DEFAULT 0,
    validation_summary_json TEXT,
    upload_date TIMESTAMP NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);

CREATE UNIQUE INDEX uq_datasets_single_active
ON datasets (is_active)
WHERE is_active = 1;
```

- Raw CSV files are stored on backend local disk (`UPLOAD_DIR` using server-generated UUID filenames) rather than inside database text blobs.
- `uq_datasets_single_active` guarantees at most one active dataset row in SQLite at any time.


---

## Phase 4 Implemented Metadata Table (`datasets`)

Implemented in `backend/app/models/dataset.py` with SQLite WAL mode and partial unique index enforcement (`uq_datasets_single_active`):

```sql
CREATE TABLE datasets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL UNIQUE,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    file_size INTEGER NOT NULL DEFAULT 0 CHECK (file_size >= 0),
    file_type VARCHAR(32) NOT NULL DEFAULT 'csv',
    row_count INTEGER NOT NULL DEFAULT 0 CHECK (row_count >= 0),
    column_count INTEGER NOT NULL DEFAULT 0 CHECK (column_count >= 0),
    status VARCHAR(32) NOT NULL DEFAULT 'ready'
        CHECK (status IN ('ready', 'registered', 'uploaded', 'validated', 'invalid', 'error', 'archived')),
    validation_status VARCHAR(32) NOT NULL DEFAULT 'pending'
        CHECK (validation_status IN ('pending', 'passed', 'passed_with_warnings', 'failed')),
    dataset_type VARCHAR(64) NOT NULL DEFAULT 'generic_csv',
    is_active BOOLEAN NOT NULL DEFAULT 0,
    is_sample_dataset BOOLEAN NOT NULL DEFAULT 0,
    validation_summary_json TEXT,
    upload_date DATETIME NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL
);

CREATE UNIQUE INDEX uq_datasets_single_active ON datasets (is_active) WHERE is_active = 1;
```

- Raw CSV payloads are stored securely on disk under `UPLOAD_DIR` with UUID filenames (`stored_filename`), never inside database text columns.
- Legacy Phase 1 `datasets` tables are upgraded automatically via `_migrate_legacy_datasets_table()` in `backend/app/core/database.py`.
