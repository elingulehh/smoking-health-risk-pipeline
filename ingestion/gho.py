"""Client for the WHO Global Health Observatory OData API (free, no key).

Docs: https://www.who.int/data/gho/info/gho-odata-api
"""

from __future__ import annotations

import logging
import time
from typing import Any, Iterator

import requests

log = logging.getLogger(__name__)

BASE_URL = "https://ghoapi.azureedge.net/api"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "smoking-health-risk-pipeline"


def _get(url: str, params: dict[str, Any] | None = None, retries: int = 5) -> dict[str, Any]:
    """GET JSON with exponential backoff (the GHO API occasionally times out)."""
    for attempt in range(retries):
        try:
            resp = SESSION.get(url, params=params, timeout=60)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            if attempt == retries - 1:
                raise
            wait = 2 ** attempt
            log.warning("GET %s failed (%s); retry %d in %ss", url, exc, attempt + 1, wait)
            time.sleep(wait)
    raise RuntimeError("unreachable")


def _paginate(url: str, params: dict[str, Any] | None = None) -> Iterator[dict[str, Any]]:
    """Yield records, following @odata.nextLink if the server pages the result."""
    while url:
        body = _get(url, params)
        yield from body.get("value", [])
        url, params = body.get("@odata.nextLink"), None


def fetch_indicator(code: str) -> list[dict[str, Any]]:
    """All country-level facts for one indicator."""
    params = {"$filter": "SpatialDimType eq 'COUNTRY'"}
    return list(_paginate(f"{BASE_URL}/{code}", params))


def fetch_countries() -> list[dict[str, Any]]:
    return list(_paginate(f"{BASE_URL}/DIMENSION/COUNTRY/DimensionValues"))
