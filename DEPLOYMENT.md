# Enterprise Multi-Agent Data Analyst - Deployment Guide

This guide outlines production deployment instructions for both the FastAPI Backend and Next.js Frontend.

## Prerequisites

- Python 3.10+
- Node.js 18+ & npm
- PostgreSQL / Supabase (Optional, defaults to SQLite / CSV)

## Backend Production Deployment

### 1. Environment Setup
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Environment Variables (`.env`)
Create a `.env` file in the root directory:
```env
# Repository Engine: 'csv', 'postgres', or 'sqlite'
DATA_REPOSITORY_TYPE=csv

# Relational Database Connection (Required if DATA_REPOSITORY_TYPE=postgres)
DATABASE_URL=postgresql://user:password@localhost:5432/aigoat

# Connection Pool Settings
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_TIMEOUT=30
DB_QUERY_TIMEOUT=5.0

# API Settings
PORT=8000
HOST=0.0.0.0
```

### 3. Database Migration
To seed/migrate the relational storage:
```bash
python -m backend.database.migrator
```

### 4. Running Backend Server
```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 4
```

---

## Frontend Production Deployment

### 1. Installation
```bash
cd frontend
npm install
```

### 2. Environment Variables (`.env.production`)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Production Build & Execution
```bash
npm run build
npm run start
```

---

## Health Check & Verification

Verify the system status via HTTP GET:
```bash
curl http://localhost:8000/health
```
Expected response:
```json
{
  "status": "HEALTHY",
  "data_service": "online",
  "agents_ready": true,
  "data_quality_score": 100.0
}
```
