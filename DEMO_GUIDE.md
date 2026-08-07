# 5-Minute Hackathon Demonstration Guide

This guide outlines the step-by-step 5-minute live demonstration flow for the **Enterprise Multi-Agent Data Analyst System**.

---

## Step-by-Step Demo Script

### 1. Dashboard Initialization (0:00 - 0:30)
- **Action**: Open the Next.js frontend (`http://localhost:3000`).
- **Narrative**: Highlight that the dashboard initializes directly from the official cleaned enterprise dataset without any manual schema mapping or code changes.
- **Key Visuals**: Data Quality Score (100%), Memory Footprint, Column Types breakdown.

### 2. Simple Business Query Execution (0:30 - 1:15)
- **Action**: Enter natural language question: *"Which region has the highest total sales amount?"*
- **Narrative**: Show how the **Query Understanding Agent** translates natural language into structured parameters (`sales_amount`, `region`, `sum`).
- **Key Visuals**: Live progress pills (**Understanding → Retrieving → Analyzing → Validating → Translating**).

### 3. Interactive Chart & Evidence Verification (1:15 - 2:00)
- **Action**: Click on the generated chart and toggle the **Evidence Card**.
- **Narrative**: Explain that every number is verified by the **Validator Agent** against ground truth data, ensuring zero hallucinations.
- **Key Visuals**: Exact field bindings, raw retrieval records count, validation audit badge.

### 4. Deeper Analytical Question (2:00 - 2:45)
- **Action**: Enter complex question: *"Compare total sales amount between Enterprise Software and Cloud Infrastructure."*
- **Narrative**: Point out the automated statistical breakdown (mean, median, standard deviation, percentile distribution).

### 5. Anomaly & Risk Analysis (2:45 - 3:30)
- **Action**: Enter question: *"Which product category has the highest return rate?"*
- **Narrative**: Highlight automated anomaly detection, identifying returned transactions and calculating total revenue at risk.

### 6. Trend & Predictive Analysis (3:30 - 4:15)
- **Action**: Enter query: *"Predict next month's sales revenue based on current trends."*
- **Narrative**: Show linear regression and time-series forecasting generated safely without mutating core enterprise storage.

### 7. Automatic Data Sync Demonstration (4:15 - 5:00)
- **Action**: Navigate to Dataset Onboarding page and upload an incremental file or trigger API sync.
- **Narrative**: Demonstrate automatic validation, duplicate detection, upsert, and version incrementing. Explain that AI automatically queries the latest data **without LLM retraining**.
