from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from search import search_dashboards as real_search_dashboards


ROOT = Path(__file__).resolve().parents[1]
APP_PATH = ROOT / "app.py"
SUBMIT_KEY = "FormSubmitter:discovery_form-Find dashboards"


def submit_query(query: str) -> AppTest:
    app = AppTest.from_file(str(APP_PATH)).run()
    app.text_input(key="query_input").set_value(query)
    app.button(key=SUBMIT_KEY).click().run()
    return app


def test_regional_revenue_query_renders_catalog_result_without_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    app = submit_query("Where can I see revenue by region?")

    assert not app.exception
    rendered_text = "\n".join(element.value for element in app.markdown)
    assert "**1. Regional Sales Dashboard**" in rendered_text
    assert "regional revenue" in rendered_text.casefold()
    assert "Displays revenue by region, compares sales territories" in rendered_text
    link_urls = [link.url for link in app.get("link_button")]
    assert link_urls[0] == "https://example.com/dashboards/regional-sales-dashboard"


def test_blank_query_shows_its_own_message() -> None:
    app = submit_query("   ")

    assert not app.exception
    assert any("Enter a business question" in item.value for item in app.info)


def test_off_topic_query_shows_no_matches_message() -> None:
    app = submit_query("What is the tallest mountain?")

    assert not app.exception
    assert any("No dashboards matched" in item.value for item in app.info)


def test_malformed_temporary_catalog_shows_useful_error(tmp_path: Path) -> None:
    bad_catalog = tmp_path / "malformed.csv"
    bad_catalog.write_text(
        "dashboard_name,description,department,metrics,keywords,url,owner\n"
        "Regional Sales Dashboard,Description,Sales,Revenue,regional,https://example.com/sales\n",
        encoding="utf-8",
    )

    def search_using_bad_catalog(query: str) -> list[dict[str, str]]:
        return real_search_dashboards(query, catalog_path=bad_catalog)

    with patch("search.search_dashboards", side_effect=search_using_bad_catalog):
        app = submit_query("revenue")

    assert not app.exception
    assert any("Could not load the dashboard catalog" in item.value for item in app.error)
    assert any("expected 7 fields, found 6" in item.value for item in app.error)
