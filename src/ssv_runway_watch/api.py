"""Zero-dependency client for the official SSV Network v4 public API."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from .constants import DEFAULT_API_BASE


class SSVApiClient:
    """Fetches mainnet clusters, operators, and APR metadata from api.ssv.network."""

    def __init__(self, base_url: str = DEFAULT_API_BASE, timeout: int = 25) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _get_json(self, path: str) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "ssv-runway-watch/0.1", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def fetch_apr_current(self) -> dict[str, Any]:
        return self._get_json("apr/current")

    def fetch_non_liquidated_clusters(self, max_pages: int = 30) -> list[dict[str, Any]]:
        clusters: list[dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            data = self._get_json(f"clusters?page={page}&perPage=100&isLiquidated=false")
            batch = data.get("clusters") or []
            clusters.extend(batch)
            total_pages = int((data.get("pagination") or {}).get("pages") or page)
            if not batch or page >= total_pages:
                break
        return clusters

    def fetch_active_operators(self, max_pages: int = 30) -> list[dict[str, Any]]:
        operators: list[dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            data = self._get_json(
                f"operators?page={page}&perPage=100&ordering=validatorsCount:desc"
            )
            batch = data.get("operators") or []
            if not batch:
                break
            for op in batch:
                if int(op.get("validators_count") or 0) > 0:
                    operators.append(op)
            total_pages = int((data.get("pagination") or {}).get("pages") or page)
            if int(batch[-1].get("validators_count") or 0) == 0 or page >= total_pages:
                break
        return operators

    def fetch_operator_or_none(self, operator_id: int) -> dict[str, Any] | None:
        try:
            return self._get_json(f"operators/{operator_id}")
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise
