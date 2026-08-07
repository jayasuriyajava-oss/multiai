# Phase 11 — Machine Learning Subsystem Documentation

## 1. Machine Learning Task Selection & Rationale

After inspecting the official enterprise dataset schema (`transaction_id`, `transaction_date`, `customer_id`, `region`, `product_category`, `sales_amount`, `quantity`, `discount_pct`, `returns_flag`, `customer_satisfaction`), two statistically valid, non-hallucinated ML tasks were selected:

1. **Returns Risk Classification**: Binary classification modeling whether a transaction is at risk of being returned (`returns_flag`).
2. **Multivariate Anomaly Detection**: Unsupervised outlier detection identifying irregular numerical patterns across transaction features.

*Note on Forecasting*: Time-series forecasting was excluded from core ML models due to limited historical frequency, ensuring no forced or statistically invalid predictions are made.

---

## 2. Risk Classification Model

- **Target Variable**: `returns_flag` (Boolean transformed to binary 0/1)
- **Features Used**:
  - *Numeric*: `sales_amount`, `quantity`, `discount_pct`, `customer_satisfaction`
  - *Categorical*: `region`, `product_category`
- **Model Architecture**: Interpretable `RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)` wrapped in an scikit-learn `Pipeline` with `StandardScaler` and `OneHotEncoder`.
- **Handling Class Imbalance & Leakage**:
  - Class imbalance handled via `class_weight='balanced'`.
  - Stratified 80/20 train/test split preventing data leakage.
- **Metrics**:
  - Precision, Recall, F1 Score, and ROC-AUC score.
- **Model Persistence**: Saved to `models/returns_classifier.joblib`.

---

## 3. Multivariate Anomaly Detection Model

- **Target Variable**: `multivariate_anomaly_score`
- **Features Used**: `sales_amount`, `quantity`, `discount_pct`, `customer_satisfaction`
- **Model Architecture**: `IsolationForest(contamination=0.15, random_state=42)`
- **Model Persistence**: Saved to `models/anomaly_detector.joblib`.

---

## 4. Model Metadata & Limitations

- Metadata persisted in `models/model_metadata.json`.
- **Limitations**: Model outputs represent statistical probabilities and distance metrics. High-risk predictions serve as automated decision-support flags requiring human review validation.
