import io
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import pandas as pd

class BaseIngestionConnector(ABC):
    """Abstract base class for all enterprise data ingestion connectors."""
    
    @abstractmethod
    def fetch_data(self) -> pd.DataFrame:
        pass

    @abstractmethod
    def get_source_type(self) -> str:
        pass

    @abstractmethod
    def get_source_name(self) -> str:
        pass


class FileIngestionConnector(BaseIngestionConnector):
    """Connector for CSV and XLSX file uploads."""

    def __init__(self, file_content: bytes, filename: str):
        self.file_content = file_content
        self.filename = filename

    def fetch_data(self) -> pd.DataFrame:
        filename_lower = self.filename.lower()
        if filename_lower.endswith(".xlsx") or filename_lower.endswith(".xls"):
            df = pd.read_excel(io.BytesIO(self.file_content))
        elif filename_lower.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(self.file_content))
        else:
            raise ValueError(f"Unsupported file format: '{self.filename}'. Expected .csv or .xlsx")
        return df

    def get_source_type(self) -> str:
        return "CSV/XLSX"

    def get_source_name(self) -> str:
        return self.filename


class RestAPIIngestionConnector(BaseIngestionConnector):
    """Simulated REST API connector for remote enterprise application integration."""

    def __init__(self, endpoint_url: str, payload_data: List[Dict[str, Any]]):
        self.endpoint_url = endpoint_url
        self.payload_data = payload_data

    def fetch_data(self) -> pd.DataFrame:
        return pd.DataFrame(self.payload_data)

    def get_source_type(self) -> str:
        return "REST_API"

    def get_source_name(self) -> str:
        return f"API:{self.endpoint_url}"


class CRMIngestionConnector(BaseIngestionConnector):
    """Simulated CRM connector (e.g. Salesforce / HubSpot)."""

    def __init__(self, crm_system: str, records: List[Dict[str, Any]]):
        self.crm_system = crm_system
        self.records = records

    def fetch_data(self) -> pd.DataFrame:
        return pd.DataFrame(self.records)

    def get_source_type(self) -> str:
        return "CRM"

    def get_source_name(self) -> str:
        return self.crm_system


class ERPIngestionConnector(BaseIngestionConnector):
    """Simulated ERP connector (e.g. SAP / NetSuite)."""

    def __init__(self, erp_system: str, records: List[Dict[str, Any]]):
        self.erp_system = erp_system
        self.records = records

    def fetch_data(self) -> pd.DataFrame:
        return pd.DataFrame(self.records)

    def get_source_type(self) -> str:
        return "ERP"

    def get_source_name(self) -> str:
        return self.erp_system
