"""Deterministic offline dashboard search and catalog validation.

The search function reads the seven-column dashboard CSV, validates every
record, ranks credible matches, and returns UI-ready records. No API key or
network access is required.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


REQUIRED_COLUMNS = (
    "dashboard_name",
    "description",
    "department",
    "metrics",
    "keywords",
    "url",
    "owner",
)
DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent / "data" / "dashboards.csv"


class CatalogError(ValueError):
    """Raised when the dashboard catalog is missing or has invalid CSV data."""


# Small, explicit concept groups help the offline search handle common BI
# paraphrases without relying on a model or external service.
_CONCEPT_GROUPS = {
    "revenue": {"revenue", "revenues", "sales", "selling", "income", "bookings", "turnover"},
    "region": {"region", "regions", "regional", "territory", "territories", "geography", "geographic", "location", "locations"},
    "performance": {"performance", "results", "outcomes"},
    "customer": {"customer", "customers", "client", "clients", "account", "accounts"},
    "retention": {"retention", "retain", "churn", "renewal", "renewals", "attrition"},
    "marketing": {"marketing", "campaign", "campaigns", "advertising", "ads"},
    "conversion": {"conversion", "conversions", "convert", "purchase", "purchases"},
    "support": {"support", "ticket", "tickets", "service", "resolution"},
    "product": {"product", "products", "feature", "features", "usage", "adoption"},
    "finance": {"finance", "financial", "budget", "spend", "expense", "expenses"},
    "pipeline": {"pipeline", "pipelines", "etl", "workflow", "workflows", "job", "jobs"},
}
_TOKEN_TO_CONCEPT = {
    token: concept
    for concept, aliases in _CONCEPT_GROUPS.items()
    for token in aliases
}
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "by", "can", "do", "for", "from",
    "i", "in", "is", "it", "me", "my", "of", "on", "or", "please", "show",
    "the", "there", "to", "want", "was", "we", "what", "when", "where", "which",
    "who", "why", "with", "would", "you", "your", "dashboard", "dashboards",
    "find", "need", "see", "tell", "about", "get", "help", "track", "view",
}
_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def _tokens(value: str) -> set[str]:
    return {
        token
        for token in _TOKEN_PATTERN.findall(value.casefold())
        if len(token) > 1 and token not in _STOP_WORDS
    }


def _concept(token: str) -> str:
    return _TOKEN_TO_CONCEPT.get(token, token)


def _load_catalog(catalog_path: str | Path | None) -> list[dict[str, str]]:
    path = Path(catalog_path).expanduser() if catalog_path is not None else DEFAULT_CATALOG_PATH
    if not path.is_absolute():
        path = (Path(__file__).resolve().parent / path).resolve()
    if not path.is_file():
        raise CatalogError(f"Dashboard catalog not found: {path}")

    records: list[dict[str, str]] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as catalog_file:
            reader = csv.reader(catalog_file, strict=True)
            try:
                header = next(reader)
            except StopIteration as exc:
                raise CatalogError(f"Dashboard catalog is empty: {path}") from exc

            normalized_header = [cell.strip() for cell in header]
            if len(normalized_header) != len(set(normalized_header)):
                raise CatalogError("Dashboard catalog has duplicate column names in its header.")
            missing = [column for column in REQUIRED_COLUMNS if column not in normalized_header]
            extra = [column for column in normalized_header if column not in REQUIRED_COLUMNS]
            if missing or extra or len(normalized_header) != len(REQUIRED_COLUMNS):
                detail = []
                if missing:
                    detail.append(f"missing columns: {', '.join(missing)}")
                if extra:
                    detail.append(f"unexpected columns: {', '.join(extra)}")
                raise CatalogError("Invalid dashboard catalog header (" + "; ".join(detail) + ").")

            for row in reader:
                line_number = reader.line_num
                if len(row) != len(normalized_header):
                    raise CatalogError(
                        f"Invalid dashboard catalog row at line {line_number}: expected "
                        f"{len(normalized_header)} fields, found {len(row)}."
                    )
                record = {column: value.strip() for column, value in zip(normalized_header, row)}
                empty = [column for column, value in record.items() if not value]
                if empty:
                    raise CatalogError(
                        f"Invalid dashboard catalog row at line {line_number}: empty value in "
                        f"{', '.join(empty)}."
                    )
                parsed_url = urlparse(record["url"])
                if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
                    raise CatalogError(
                        f"Invalid dashboard catalog row at line {line_number}: url must be an absolute http(s) URL."
                    )
                records.append(record)
    except CatalogError:
        raise
    except (OSError, UnicodeError, csv.Error) as exc:
        line_info = f" near line {reader.line_num}" if "reader" in locals() else ""
        raise CatalogError(f"Could not parse dashboard catalog{line_info}: {exc}") from exc

    if not records:
        raise CatalogError(f"Dashboard catalog has a valid header but no dashboard rows: {path}")
    return records


def _record_concepts(record: dict[str, str]) -> dict[str, set[str]]:
    return {
        "dashboard_name": {_concept(token) for token in _tokens(record["dashboard_name"])},
        "description": {_concept(token) for token in _tokens(record["description"])},
        "department": {_concept(token) for token in _tokens(record["department"])},
        "metrics": {_concept(token) for token in _tokens(record["metrics"])},
        "keywords": {_concept(token) for token in _tokens(record["keywords"])},
    }


def _score(query_concepts: set[str], record: dict[str, str]) -> tuple[float, set[str]]:
    fields = _record_concepts(record)
    weights = {"dashboard_name": 3.0, "metrics": 2.4, "keywords": 2.0, "description": 1.6, "department": 1.1}
    total = 0.0
    matched: set[str] = set()
    for concept in query_concepts:
        best = max((weight for field, weight in weights.items() if concept in fields[field]), default=0.0)
        if best:
            total += best
            matched.add(concept)
    if not matched:
        return 0.0, matched
    # Reward coverage so multi-part requests prefer a dashboard matching more
    # of the user's intent over a one-term match.
    coverage = len(matched) / max(1, len(query_concepts))
    return total * (0.65 + 0.35 * coverage), matched


def _make_reason(query_concepts: set[str], matched: set[str], record: dict[str, str]) -> str:
    if {"revenue", "region"}.issubset(query_concepts & matched):
        lead = "Matches your request for regional revenue."
    else:
        labels = sorted(matched)
        lead = f"Matches your request about {', '.join(labels)}."
    evidence = record["description"]
    if record["metrics"].casefold() not in evidence.casefold():
        evidence += f" Key metrics include {record['metrics']}."
    return f"{lead} {evidence}"


def search_dashboards(query: str, catalog_path: str | Path | None = None) -> list[dict[str, str]]:
    """Return up to three deterministic catalog matches for ``query``.

    Results are dictionaries with exactly ``dashboard_name``, ``department``,
    ``reason``, and ``url``. Blank input and queries without a credible catalog
    match return an empty list. A malformed, missing, or unreadable catalog
    raises :class:`CatalogError` with details suitable for an application UI.

    ``catalog_path`` may be absolute or relative to this project directory; by
    default the project-local ``data/dashboards.csv`` is used.
    """
    if not isinstance(query, str) or not query.strip():
        return []
    catalog = _load_catalog(catalog_path)
    raw_tokens = _tokens(query)
    query_concepts = {_concept(token) for token in raw_tokens}
    if not query_concepts:
        return []

    ranked: list[tuple[float, str, dict[str, str], set[str]]] = []
    for record in catalog:
        score, matched = _score(query_concepts, record)
        # No shared meaningful concepts is an unambiguous no-match. One shared
        # concept is enough for short queries; longer queries require some
        # reasonable coverage to avoid weak, generic recommendations.
        coverage = len(matched) / len(query_concepts)
        if score <= 0 or (len(query_concepts) >= 5 and coverage < 0.2):
            continue
        ranked.append((score, record["dashboard_name"].casefold(), record, matched))

    ranked.sort(key=lambda item: (-item[0], item[1]))
    results = []
    for _, _, record, matched in ranked[:3]:
        results.append(
            {
                "dashboard_name": record["dashboard_name"],
                "department": record["department"],
                "reason": _make_reason(query_concepts, matched, record),
                "url": record["url"],
            }
        )
    return results
