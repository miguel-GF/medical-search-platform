"""Collector for the public study catalog and Puebla prices of Laboratorio Dr. Simi.

Laboratorio Clínico Dr. Simi (Farmacias Similares group) publishes its study
catalog and per-unit prices through the same public, unauthenticated JSON API
its website uses (``portal.ssdrsimi.com.mx/API_SSS/api``). This adapter reads
only the catalog endpoints (categories, studies, studies per unit) and keeps the
rows of units in the state of Puebla. It never calls patient, result, login,
order, supplier or job endpoints and respects robots.txt for its user agent.

Records are raw evidence: no clinical equivalence is inferred here.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from collections.abc import Iterable, Mapping
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any
from urllib import robotparser
from urllib.parse import urlencode, urlparse

import httpx

from ..models import Observation, SourceRecord, SourceSpec
from .http import MAX_PROVIDER_RESPONSE_BYTES, bounded_response_bytes, request_with_same_host_redirects
from .public_transport import PublicAddressTransport

DR_SIMI_API_ORIGIN = "https://portal.ssdrsimi.com.mx"
DR_SIMI_API_BASE = f"{DR_SIMI_API_ORIGIN}/API_SSS/api"
DR_SIMI_SITE = "https://www.ssdrsimi.com.mx"
DR_SIMI_USER_AGENT = "PrueviaCollector/0.1 (+https://pruevia.com.mx)"
PUEBLA_STATE_ID = 21
# Non-clinical categories are skipped (toys, orthopedic goods, dental products).
SKIPPED_CATEGORY_NAMES = {"juguete", "ortopedicos", "ortopédicos"}
MAX_CATEGORIES = 100
MAX_STUDIES = 5_000
MAX_UNIT_ROWS = 20_000
MAX_RESPONSE_BYTES = MAX_PROVIDER_RESPONSE_BYTES
MAX_TEXT = 2_000


def _text(value: Any) -> str:
    return " ".join(str(value or "").split())[:MAX_TEXT]


def _minor(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        amount = Decimal(str(value).replace(",", "")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None
    if not amount.is_finite() or amount <= 0 or amount > Decimal(10_000_000):
        return None
    return int(amount * 100)


class DrSimiCatalogClient:
    def __init__(
        self,
        *,
        timeout_seconds: float = 60.0,
        max_attempts: int = 3,
        retry_backoff_seconds: float = 2.0,
        request_delay_seconds: float = 0.25,
        respect_robots: bool = True,
        client: httpx.Client | None = None,
    ) -> None:
        if not 1 <= max_attempts <= 5:
            raise ValueError("max_attempts must be between 1 and 5")
        if not 0 <= request_delay_seconds <= 10:
            raise ValueError("request_delay_seconds must be between 0 and 10")
        self.max_attempts = max_attempts
        self.retry_backoff_seconds = retry_backoff_seconds
        self.request_delay_seconds = request_delay_seconds
        self.respect_robots = respect_robots
        self._robots: robotparser.RobotFileParser | None = None
        self._robots_loaded = False
        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=timeout_seconds, follow_redirects=False, trust_env=False, transport=PublicAddressTransport()
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _allowed(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        if not self._robots_loaded:
            parser = robotparser.RobotFileParser()
            try:
                response = self._client.get(f"{DR_SIMI_API_ORIGIN}/robots.txt", headers={"User-Agent": DR_SIMI_USER_AGENT, "Accept-Encoding": "identity"})
                try:
                    if response.status_code in (404, 410):
                        parser = None  # type: ignore[assignment]
                    elif response.status_code >= 400:
                        parser.parse(["User-agent: *", "Disallow: /"])
                    else:
                        parser.parse(bounded_response_bytes(response, max_bytes=256 * 1024).decode("utf-8", "replace").splitlines())
                finally:
                    response.close()
            except (httpx.HTTPError, ValueError):
                parser = robotparser.RobotFileParser()
                parser.parse(["User-agent: *", "Disallow: /"])
            self._robots = parser
            self._robots_loaded = True
        return self._robots is None or self._robots.can_fetch(DR_SIMI_USER_AGENT, url)

    def get(self, path: str, params: Mapping[str, Any]) -> Mapping[str, Any]:
        url = f"{DR_SIMI_API_BASE}/{path}?{urlencode(params)}"
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "portal.ssdrsimi.com.mx":
            raise ValueError("Dr. Simi request left the official host")
        if not self._allowed(url):
            raise PermissionError("Dr. Simi catalog endpoint is disallowed by robots.txt")
        for attempt in range(1, self.max_attempts + 1):
            if self.request_delay_seconds:
                time.sleep(self.request_delay_seconds)
            try:
                response = request_with_same_host_redirects(
                    self._client.get,
                    url,
                    allowed_url=DR_SIMI_API_ORIGIN,
                    max_redirects=3,
                    headers={"Accept": "application/json", "Accept-Encoding": "identity", "User-Agent": DR_SIMI_USER_AGENT},
                )
                try:
                    response.raise_for_status()
                    payload = json.loads(bounded_response_bytes(response, max_bytes=MAX_RESPONSE_BYTES))
                finally:
                    response.close()
                if not isinstance(payload, Mapping) or payload.get("success") is not True or not isinstance(payload.get("data"), Mapping):
                    raise ValueError(f"Dr. Simi response is not a successful object: {path}")
                return payload["data"]
            except (httpx.HTTPStatusError, httpx.RequestError):
                if attempt == self.max_attempts:
                    raise
                time.sleep(self.retry_backoff_seconds * attempt)
        raise RuntimeError("unreachable")

    def categories(self) -> list[Mapping[str, Any]]:
        rows = self.get("categorias", {"limit": MAX_CATEGORIES}).get("categorias")
        if not isinstance(rows, list) or len(rows) > MAX_CATEGORIES:
            raise ValueError("Dr. Simi categories payload is invalid")
        return [row for row in rows if isinstance(row, Mapping)]

    def studies(self, category_id: int) -> list[Mapping[str, Any]]:
        rows = self.get("estudios", {"categoriaId": int(category_id), "limit": MAX_STUDIES}).get("estudios")
        if not isinstance(rows, list) or len(rows) > MAX_STUDIES:
            raise ValueError("Dr. Simi studies payload is invalid")
        return [row for row in rows if isinstance(row, Mapping)]

    def units_for_study(self, study_id: int) -> list[Mapping[str, Any]]:
        rows = self.get("estudiosporunidad", {"estudioId": int(study_id), "limit": 10000}).get("estudios")
        if rows is None:
            return []
        if not isinstance(rows, list) or len(rows) > MAX_UNIT_ROWS:
            raise ValueError("Dr. Simi per-unit payload is invalid")
        return [row for row in rows if isinstance(row, Mapping)]


class DrSimiCatalogAdapter:
    source = SourceSpec(
        source_key="dr_simi_catalog_puebla",
        name="Análisis Clínicos del Dr. Simi — Puebla (catálogo y precios)",
        source_type="provider_official",
        usage_policy_status="review_required",
        expected_min_records=50,
        endpoint_type="api",
        endpoint_url=f"{DR_SIMI_API_BASE}/estudios",
        parser_version="0.1.0",
    )

    def __init__(self, client: DrSimiCatalogClient, *, max_studies: int | None = None) -> None:
        if max_studies is not None and not 1 <= max_studies <= MAX_STUDIES:
            raise ValueError("max_studies must be between 1 and 5000")
        self.client = client
        self.max_studies = max_studies

    def collect(self) -> Iterable[SourceRecord]:
        seen: set[int] = set()
        visited = 0
        for category in self.client.categories():
            name = _text(category.get("categoria"))
            if category.get("activo") is False or name.casefold().strip() in SKIPPED_CATEGORY_NAMES:
                continue
            for study in self.client.studies(int(category["categoria_id"])):
                study_id = study.get("estudio_id")
                if not isinstance(study_id, int) or study_id in seen or study.get("activo") is False:
                    continue
                seen.add(study_id)
                if self.max_studies is not None and visited >= self.max_studies:
                    return
                visited += 1
                record = study_to_record(study, self.client.units_for_study(study_id))
                if record is not None:
                    yield record


def study_to_record(study: Mapping[str, Any], unit_rows: list[Mapping[str, Any]]) -> SourceRecord | None:
    """One record per study offered in at least one Puebla unit with a price."""

    study_id = int(study["estudio_id"])
    title = _text(study.get("estudio"))
    if not title:
        raise ValueError("Dr. Simi study requires a name")
    units = []
    for row in unit_rows:
        if row.get("estado_id") != PUEBLA_STATE_ID or row.get("activo") is False or row.get("estudio_id") != study_id:
            continue
        price = _minor(row.get("precio"))
        if price is None:
            continue
        units.append({
            "unit_id": row.get("unidad_id"),
            "unit_name": _text(row.get("unidad")),
            "city": _text(row.get("ciudad")),
            "price_minor": price,
            "performed_in_unit": bool(row.get("realiza_en_unidad")),
        })
    if not units:
        return None
    counts = Counter(unit["price_minor"] for unit in units)
    uniform = len(counts) == 1
    prices = {"regular": units[0]["price_minor"]} if uniform else {}
    product_url = f"{DR_SIMI_SITE}/estudios"
    payload = {
        "provider_brand": "Análisis Clínicos del Dr. Simi",
        "market": "Puebla",
        "department": _text(study.get("categoria")),
        "subcategory": _text(study.get("subcategoria")),
        "provider_display_name": title,
        "provider_external_id": str(study_id),
        "provider_sku": _text(study.get("clave_estudio")) or None,
        "product_url": product_url,
        "prices": prices,
        "price_varies_by_unit": not uniform,
        "price_range_minor": {"min": min(counts), "max": max(counts)},
        "unit_prices": sorted(units, key=lambda unit: (unit["city"], unit["unit_name"])),
        "indications": _text(study.get("indicaciones")) or None,
        "requires_medical_order": _text(study.get("orden_medica")) or None,
        "is_imaging": bool(study.get("gabinete")),
        "updated_at": _text(study.get("fecha_modifico")) or None,
    }
    observations = [
        Observation(entity_type="offer", attribute_name="provider_display_name", observed_value=title),
        Observation(entity_type="offer", attribute_name="provider_external_id", observed_value=str(study_id)),
        Observation(entity_type="offer", attribute_name="department", observed_value=payload["department"]),
        Observation(entity_type="offer", attribute_name="product_url", observed_value=product_url),
        Observation(entity_type="price", attribute_name="unit_prices", observed_value=payload["unit_prices"]),
    ]
    if prices:
        observations.append(Observation(entity_type="price", attribute_name="prices", observed_value=prices))
    return SourceRecord(
        source_key="dr_simi_catalog_puebla",
        record_type="provider_offer_price",
        external_record_id=str(study_id),
        source_url=product_url,
        payload=payload,
        observations=tuple(observations),
    )
