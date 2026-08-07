"""
backend/config/dataset_config.py
─────────────────────────────────────────────────────────────────────────────
Single source of truth for the official hackathon dataset location.

ALL backend components must obtain the dataset path exclusively through
OfficialDatasetConfig.resolve_dataset_path() — never via hard-coded strings.
"""

import os
from pathlib import Path
from typing import Optional

# ── Directory paths ────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent   # d:/aigoat
OFFICIAL_DATA_DIR = PROJECT_ROOT / "data" / "official"
LEGACY_DATASETS_DIR = PROJECT_ROOT / "datasets"                # kept for migration only

SUPPORTED_FORMATS = (".csv", ".xlsx", ".xls")

# ── Application mode ───────────────────────────────────────────────────────
APP_MODE = os.getenv("APP_MODE", "development").lower()          # "production" | "development"
DATASET_MODE = os.getenv("DATASET_MODE", "official").lower()     # "official" | "legacy"


class OfficialDatasetConfig:
    """Resolves the single authoritative dataset file from data/official/."""

    @staticmethod
    def resolve_dataset_path() -> Path:
        """
        Scan data/official/ and return the single dataset file path.

        Raises:
            FileNotFoundError  – no supported file found
            RuntimeError       – multiple supported files found (ambiguous)
        """
        if not OFFICIAL_DATA_DIR.exists():
            OFFICIAL_DATA_DIR.mkdir(parents=True, exist_ok=True)

        candidates = [
            f for f in OFFICIAL_DATA_DIR.iterdir()
            if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS
        ]

        if len(candidates) == 0:
            raise FileNotFoundError(
                "Official dataset not found. "
                f"Place the cleaned hackathon CSV/XLSX file inside {OFFICIAL_DATA_DIR}."
            )

        if len(candidates) > 1:
            names = [f.name for f in candidates]
            raise RuntimeError(
                "Multiple official datasets detected. "
                f"Keep only one production dataset inside {OFFICIAL_DATA_DIR}. "
                f"Found: {names}"
            )

        return candidates[0]

    @staticmethod
    def get_dataset_info() -> dict:
        """Return basic info dict about the resolved dataset file."""
        try:
            path = OfficialDatasetConfig.resolve_dataset_path()
            stat = path.stat()
            return {
                "status": "READY",
                "filename": path.name,
                "format": path.suffix.lower(),
                "size_bytes": stat.st_size,
                "path": str(path),
            }
        except FileNotFoundError as e:
            return {"status": "MISSING", "error": str(e)}
        except RuntimeError as e:
            return {"status": "AMBIGUOUS", "error": str(e)}
        except Exception as e:
            return {"status": "ERROR", "error": str(e)}

    @staticmethod
    def is_production() -> bool:
        return APP_MODE == "production"
