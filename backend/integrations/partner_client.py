"""
backend/integrations/partner_client.py
───────────────────────────────────────
A single, reusable HTTP client for calling an external partner website API.
All calls go through this class so API-key handling is centralised and
we never scatter raw HTTP calls across multiple files.

Supported partner API shape (gaming-laptop store example):
  GET  /api/public/laptops
  GET  /api/public/laptops/:id
  GET  /api/public/reviews?laptopId=...
  POST /api/public/reviews
  POST /api/public/cart

The class tries the `x-api-key` header first; falls back to `Authorization: Bearer`.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

# Hard timeout so the tracking endpoint is never blocked
_DEFAULT_TIMEOUT = 10.0


class PartnerAPIError(Exception):
    """Raised when the partner API returns an unexpected response."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class PartnerClient:
    """
    Reusable HTTP client for a single connected external website.

    Parameters
    ----------
    base_url : str
        Root URL of the partner website, e.g. ``https://shop.example.com``.
    api_key  : str
        The **plaintext** API key (already decrypted before being passed here).
        Never logged by this class.
    timeout  : float
        Request timeout in seconds.
    """

    def __init__(self, base_url: str, api_key: str, timeout: float = _DEFAULT_TIMEOUT):
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key          # kept private, never logged
        self.timeout = timeout

    # ─── Internal HTTP helpers ────────────────────────────────────────────────

    def _headers(self) -> Dict[str, str]:
        return {
            "x-api-key": self._api_key,
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
        }

    def _get(self, path: str, params: Optional[Dict] = None) -> Any:
        url = f"{self.base_url}{path}"
        try:
            response = httpx.get(url, headers=self._headers(), params=params or {}, timeout=self.timeout)
        except httpx.ConnectError:
            raise PartnerAPIError("Website/API unreachable – connection refused or DNS failure")
        except httpx.TimeoutException:
            raise PartnerAPIError("API timeout – the partner website did not respond in time")
        except Exception as exc:
            raise PartnerAPIError(f"Unexpected network error: {exc}")

        self._raise_for_status(response)
        return self._parse_json(response)

    def _post(self, path: str, json_body: Dict) -> Any:
        url = f"{self.base_url}{path}"
        try:
            response = httpx.post(url, headers=self._headers(), json=json_body, timeout=self.timeout)
        except httpx.ConnectError:
            raise PartnerAPIError("Website/API unreachable")
        except httpx.TimeoutException:
            raise PartnerAPIError("API timeout")

        self._raise_for_status(response)
        return self._parse_json(response)

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code == 200:
            return
        if response.status_code == 401:
            raise PartnerAPIError("Invalid API key (401 Unauthorized)", status_code=401)
        if response.status_code == 403:
            raise PartnerAPIError("Access forbidden (403 Forbidden)", status_code=403)
        if response.status_code == 404:
            raise PartnerAPIError("Partner API endpoint not found (404) – API may not be supported", status_code=404)
        raise PartnerAPIError(
            f"Partner API returned HTTP {response.status_code}",
            status_code=response.status_code,
        )

    @staticmethod
    def _parse_json(response: httpx.Response) -> Any:
        try:
            return response.json()
        except Exception:
            raise PartnerAPIError("Partner API returned invalid JSON")

    # ─── Public API ──────────────────────────────────────────────────────────

    def test_connection(self) -> Dict[str, Any]:
        """
        Verify the API key and connectivity by fetching the product list.
        Returns a dict with keys: status, message, product_count.
        """
        try:
            data = self._get("/api/public/laptops")
            products = data if isinstance(data, list) else data.get("data", data.get("laptops", data.get("products", [])))
            return {
                "status": "connected",
                "message": "Connection successful",
                "product_count": len(products) if isinstance(products, list) else 0,
            }
        except PartnerAPIError as exc:
            code = exc.status_code
            if code == 401:
                return {"status": "invalid_key", "message": str(exc)}
            if code == 404:
                return {"status": "unsupported", "message": str(exc)}
            return {"status": "unreachable", "message": str(exc)}

    def fetch_products(self) -> List[Dict]:
        """Return a list of products/laptops from the partner API."""
        data = self._get("/api/public/laptops")
        if isinstance(data, list):
            return data
        # Handle wrapped responses: {data: [...]} / {laptops: [...]} / {products: [...]}
        for key in ("data", "laptops", "products", "items"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return [data] if isinstance(data, dict) else []

    def fetch_product(self, product_id: str) -> Dict:
        """Return details for a single product."""
        return self._get(f"/api/public/laptops/{product_id}")

    def fetch_reviews(self, product_id: Optional[str] = None) -> List[Dict]:
        """Return reviews, optionally filtered by product_id."""
        params = {"laptopId": product_id} if product_id else {}
        data = self._get("/api/public/reviews", params=params)
        if isinstance(data, list):
            return data
        for key in ("data", "reviews", "items"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return []

    def post_review(self, payload: Dict) -> Dict:
        """Submit a review to the partner API."""
        return self._post("/api/public/reviews", payload)

    def post_cart(self, payload: Dict) -> Dict:
        """Add an item to the partner website cart."""
        return self._post("/api/public/cart", payload)
