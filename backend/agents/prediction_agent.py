import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
import joblib

from backend.services.dataset_service import DatasetService

class PredictionAgent:
    """Prediction & ML Agent performing statistically validated risk classification and multivariate anomaly detection."""

    def __init__(self, models_dir: Optional[str] = None, dataset_service: Optional[DatasetService] = None):
        if models_dir is None:
            base_dir = Path(__file__).resolve().parent.parent.parent
            models_dir = str(base_dir / "models")
        self.models_dir = Path(models_dir)
        self.dataset_service = dataset_service or DatasetService()
        self._clf_pipeline = None
        self._iso_pipeline = None
        self._metadata = None
        self._load_models()

    def _load_models(self):
        clf_path = self.models_dir / "returns_classifier.joblib"
        iso_path = self.models_dir / "anomaly_detector.joblib"
        meta_path = self.models_dir / "model_metadata.json"

        if clf_path.exists():
            self._clf_pipeline = joblib.load(clf_path)
        if iso_path.exists():
            self._iso_pipeline = joblib.load(iso_path)
        if meta_path.exists():
            with open(meta_path, "r") as f:
                self._metadata = json.load(f)

    def predict_risk(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Predicts return risk probabilities for given records using the balanced RandomForest model."""
        if not self._clf_pipeline or not records:
            return {"status": "UNAVAILABLE", "predictions": []}

        df = pd.DataFrame(records)
        required_cols = ['sales_amount', 'quantity', 'discount_pct', 'customer_satisfaction', 'region', 'product_category']
        for c in required_cols:
            if c not in df.columns:
                df[c] = 0 if c in ['sales_amount', 'quantity', 'discount_pct', 'customer_satisfaction'] else "Unknown"

        X = df[required_cols]
        probs = self._clf_pipeline.predict_proba(X)[:, 1] if hasattr(self._clf_pipeline, "predict_proba") else [0.0]*len(df)

        predictions = []
        for i, prob in enumerate(probs):
            risk_level = "HIGH" if prob > 0.6 else ("MEDIUM" if prob > 0.3 else "LOW")
            predictions.append({
                "record_index": i,
                "transaction_id": df.iloc[i].get("transaction_id", f"REC-{i}"),
                "return_risk_probability": round(float(prob), 4),
                "risk_level": risk_level,
                "human_review_required": (risk_level == "HIGH")
            })

        return {
            "status": "SUCCESS",
            "model_used": self._metadata.get("returns_classifier", {}).get("model_name", "RandomForestClassifier"),
            "target": "returns_flag / return_risk",
            "predictions": predictions
        }

    def detect_anomalies(self, records: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Detects multivariate anomalies using IsolationForest."""
        if not self._iso_pipeline:
            return {"status": "UNAVAILABLE", "anomalies": []}

        if records is None:
            df = self.dataset_service.get_dataframe()
        else:
            df = pd.DataFrame(records)

        scaler = self._iso_pipeline["scaler"]
        model = self._iso_pipeline["model"]
        features = self._iso_pipeline["features"]

        X_num = df[features].fillna(0)
        X_scaled = scaler.transform(X_num)
        scores = model.decision_function(X_scaled)
        preds = model.predict(X_scaled)  # -1 for anomaly, 1 for normal

        anomalies = []
        for i, (pred, score) in enumerate(zip(preds, scores)):
            if pred == -1:
                anomalies.append({
                    "record_index": i,
                    "transaction_id": df.iloc[i].get("transaction_id", f"REC-{i}"),
                    "anomaly_score": round(float(score), 4),
                    "is_anomaly": True,
                    "details": f"Outlier detected in features: {features}"
                })

        return {
            "status": "SUCCESS",
            "model_used": "IsolationForest",
            "total_records_analyzed": len(df),
            "anomalies_found": len(anomalies),
            "anomalies": anomalies
        }

    def get_model_metadata(self) -> Dict[str, Any]:
        return self._metadata or {}
