# Enterprise Multi-Agent Data Analyst - System Architecture

```
                   USER
                    │
                    ▼
            NEXT.JS DASHBOARD
                    │
                    ▼
            FASTAPI API ROUTER
                    │
                    ▼
            ORCHESTRATOR AGENT
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
      Query       Data       Analysis
      Agent       Agent       Agent
        │           │           │
        └───────────┼───────────┘
                    ▼
             Prediction Agent
                    │
                    ▼
          Visualization Agent
                    │
                    ▼
             Insight Agent
                    │
                    ▼
            Validation Agent
                    │
                    ▼
          EXPLAINABLE RESPONSE
                    ▲
                    │
              DATA LAYER
                    ▲
                    │
        CLEANED DATASET / RELATIONAL DB
```

## Agent Roles & Responsibilities

1. **Orchestrator Agent**: Manages query routing, constructs execution plans, and coordinates sub-agents.
2. **Query Understanding Agent**: Parses natural language into schema-safe structured query parameters without hallucinating column names.
3. **Data Retrieval Agent**: Executes safe read-only queries against the dataset using the query engine adapter.
4. **Analysis Agent**: Calculates statistical distributions (mean, median, std, percentiles) and identifies correlations.
5. **Prediction Agent**: Computes trend forecasting and linear regression models.
6. **Visualization Agent**: Selects chart types (bar, line, scatter) and produces UI chart configurations.
7. **Validator Agent**: Compares draft outputs against ground truth data, verifying numbers and columns before user presentation.
8. **Insight Agent**: Translates technical statistical outputs into clear executive summaries and business takeaways.

## Data Layer & Repository Abstraction

- **`BaseDatasetRepository`**: Core interface providing `get_dataframe()`, `reload()`, and dataset version tracking.
- **`CSVDatasetRepository`**: Read-only Pandas file adapter.
- **`PostgresDatasetRepository`**: PostgreSQL/Supabase relational adapter with connection pooling (`QueuePool`), statement timeouts (`statement_timeout=5000ms`), and read-only query enforcement (`SET TRANSACTION READ ONLY`).
- **Data Synchronization**: Ingestion connectors supporting CSV/XLSX uploads, REST APIs, CRM, and ERP integrations with audit logging (`sync_audit_logs`).
