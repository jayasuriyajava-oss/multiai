# API Documentation

The Multi-Agent Data Analyst REST API is built on FastAPI.

Base URL: `http://localhost:8000`

---

## System Endpoints

### `GET /health`
Returns service status, component health, and data quality score.
```json
{
  "status": "HEALTHY",
  "data_service": "online",
  "agents_ready": true,
  "data_quality_score": 100.0
}
```

---

## Dataset Endpoints

### `GET /dataset/schema`
Returns schema definition, field types, missing values, and column classifications.

### `GET /dataset/summary`
Returns statistical summary and sample values for each column.

### `GET /dataset/profile`
Returns full profile including shape, memory footprint, data quality score, and category distributions.

---

## Query & Orchestration Endpoints

### `POST /query/execute`
Processes a natural language question through the multi-agent orchestration pipeline.

#### Request Body
```json
{
  "user_question": "Which region has the highest total sales amount?"
}
```

#### Response
```json
{
  "status": "SUCCESS",
  "result_summary": "North America leads in total sales amount...",
  "data": [...],
  "data_quality_score": 100.0,
  "evidence": {
    "fields_used": ["region", "sales_amount"],
    "row_count": 15,
    "validation_passed": true
  }
}
```

---

## Synchronization Endpoints

### `POST /sync/upload`
Uploads an incremental CSV or XLSX dataset file.

### `POST /sync/trigger`
Triggers synchronization from a generic connector (`REST_API`, `CRM`, `ERP`).

### `GET /sync/audit-logs`
Retrieves historical sync audit logs.
