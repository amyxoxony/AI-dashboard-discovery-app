import csv
from pathlib import Path

import pytest

from search import CatalogError, REQUIRED_COLUMNS, search_dashboards


def write_catalog(path: Path, rows: list[dict[str, str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path


@pytest.fixture
def sample_catalog(tmp_path: Path) -> Path:
    rows = [
        {
            "dashboard_name": "Regional Sales Dashboard",
            "description": "Tracks sales revenue by region and territory, with a quoted comma in this description.",
            "department": "Sales",
            "metrics": "Revenue, bookings, quota attainment",
            "keywords": "regional revenue, sales, territories",
            "url": "https://example.com/regional-sales",
            "owner": "Sales Analytics",
        },
        {
            "dashboard_name": "Sales Pipeline Dashboard",
            "description": "Tracks open sales opportunities and expected close dates.",
            "department": "Sales Operations",
            "metrics": "Pipeline value, opportunity count, forecast accuracy",
            "keywords": "sales pipeline, forecast, deals",
            "url": "https://example.com/sales-pipeline",
            "owner": "Revenue Operations",
        },
        {
            "dashboard_name": "Support Ticket Dashboard",
            "description": "Tracks customer support volume and resolution times.",
            "department": "Customer Support",
            "metrics": "Ticket volume, resolution time, satisfaction",
            "keywords": "support, tickets, service",
            "url": "https://example.com/support",
            "owner": "Support Analytics",
        },
    ]
    return write_catalog(tmp_path / "dashboards.csv", rows)


def test_direct_query_ranks_regional_revenue_first(sample_catalog: Path) -> None:
    results = search_dashboards("Where can I see revenue by region?", sample_catalog)

    assert results
    assert results[0]["dashboard_name"] == "Regional Sales Dashboard"
    assert set(results[0]) == {"dashboard_name", "department", "reason", "url"}
    assert "regional revenue" in results[0]["reason"].casefold()
    assert results[0]["url"] == "https://example.com/regional-sales"
    assert len(results) <= 3


def test_paraphrase_matches_sales_territory_dashboard(sample_catalog: Path) -> None:
    results = search_dashboards("Show me sales performance across territories", sample_catalog)

    assert results
    assert results[0]["dashboard_name"] == "Regional Sales Dashboard"


@pytest.mark.parametrize("query", ["", "   ", "?", "by and the"])
def test_blank_or_nonmeaningful_query_returns_empty(query: str, sample_catalog: Path) -> None:
    assert search_dashboards(query, sample_catalog) == []


def test_off_topic_query_returns_no_results(sample_catalog: Path) -> None:
    assert search_dashboards("What is the weather temperature and humidity?", sample_catalog) == []


def test_quoted_commas_are_parsed_in_catalog_fields(sample_catalog: Path) -> None:
    result = search_dashboards("revenue by region", sample_catalog)[0]
    assert result["dashboard_name"] == "Regional Sales Dashboard"


def test_wrong_row_width_raises_useful_catalog_error(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text(
        ",".join(REQUIRED_COLUMNS)
        + "\nRegional Dashboard,Description,Sales,Revenue,keywords,https://example.com\n",
        encoding="utf-8",
    )

    with pytest.raises(CatalogError, match=r"line 2: expected 7 fields, found 6"):
        search_dashboards("revenue", path)


def test_missing_header_column_raises_useful_catalog_error(tmp_path: Path) -> None:
    path = tmp_path / "bad_header.csv"
    path.write_text("dashboard_name,description,department\n", encoding="utf-8")

    with pytest.raises(CatalogError, match="missing columns"):
        search_dashboards("revenue", path)


def test_default_catalog_path_is_project_relative() -> None:
    results = search_dashboards("revenue by region")

    assert results
