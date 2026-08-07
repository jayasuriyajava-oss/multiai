# Multi-Agent Data Analyst for Enterprise Decision Support

A modern, high-performance multi-agent analytics platform designed for enterprise decision support.

## Overview
This platform ingests enterprise dataset files, inspects schemas, classifies data types, generates dataset profiles, and exposes clean, read-only data service APIs and safe query engines.

---

## Phase 1 & Phase 2 Architecture

- **Backend Framework**: Python FastAPI (`backend/main.py`)
- **Data Engine**: Pandas & NumPy (`backend/services/dataset_service.py`, `backend/analytics/query_engine.py`)
- **Query Engine**: Schema-validated structured query interpreter (`backend/analytics/query_engine.py`)
- **Immutability Guarantee**: Read-only Repository Abstraction (`backend/data/dataset_repo.py`)
- **Validation**: Schema integrity, type inferencing, field validation (`backend/validation/dataset_validator.py`)
- **Schemas**: Pydantic models (`backend/schemas/dataset.py`, `backend/schemas/query.py`)
- **Frontend Framework**: Next.js 14 / TypeScript / Tailwind CSS (`frontend/`)

---

## Directory Structure

```
d:/aigoat/
├── backend/
│   ├── api/          # FastAPI routes (/health, /dataset/*, /query/execute)
│   ├── agents/       # Placeholder for future AI agents
│   ├── analytics/    # Query engine & statistical analysis helpers
│   ├── data/         # Read-only dataset repository layer
│   ├── database/     # Supabase/PostgreSQL compatibility layer
│   ├── ml/           # Machine learning abstractions placeholder
│   ├── schemas/      # Pydantic schemas (dataset & query)
│   ├── services/     # Dataset service logic & type classifier
│   ├── validation/   # Data integrity validation
│   ├── main.py       # FastAPI application root
│   └── requirements.txt
├── datasets/         # Cleaned enterprise datasets
│   └── enterprise_dataset.csv
├── frontend/         # Next.js frontend application
├── tests/            # Pytest suite (Phase 1 & Phase 2)
├── models/           # ML model artifacts directory
├── docs/             # Documentation
├── scripts/          # Automation scripts
├── README.md
└── .env.example
```

---

## API Endpoints

- `GET /health` : Returns system health status and dataset row/column counts.
- `GET /dataset/schema` : Exposes detailed machine-readable schema and inferred types (`numeric`, `categorical`, `datetime`, `boolean`, `text`).
- `GET /dataset/summary` : Returns summary statistics for each column.
- `GET /dataset/profile` : Provides data quality scores, missing cell percentages, and statistical distributions.
- `POST /query/execute` : Accepts a structured JSON query payload to safely filter, sort, group, aggregate, and limit dataset rows without arbitrary code execution.

### Structured Query Payload Example

```json
{
  "dimension": "region",
  "metric": "sales_amount",
  "aggregation": "sum",
  "sort": "descending",
  "limit": 5,
  "filters": [
    {
      "field": "transaction_date",
      "operator": "gte",
      "value": "2024-01-01"
    }
  ]
}
```

---

## Running Tests

```bash
# Run pytest across test suite
python -m pytest
```
