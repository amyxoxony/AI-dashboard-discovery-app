# BI Dashboard Discovery Agent

A Streamlit demo that recommends BI dashboards from a catalog based on a user's business question. The Modern SaaS interface uses a pale blue and teal palette, and search works locally without an API key.

## Features

- Deterministic, offline search with a sample dashboard catalog.
- Up to three ranked recommendations with department, catalog-based reason, and link.
- Clear messages for blank requests, no matches, and invalid catalog data.
- CSV validation for the seven required columns and malformed row widths, including quoted commas.
- Automated backend tests and Streamlit UI tests with AppTest.

The sample dashboard records and `example.com` URLs are fictional. Replace them with approved catalog data before connecting the app to real dashboards.

## Run locally

From the project folder, create and activate the virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`. Search does not require an API key.

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

## Run automated tests

In a second terminal, from the project folder, activate the same environment and run:

```bash
source .venv/bin/activate
python -m pytest -q
```

The UI tests use Streamlit AppTest to submit a regional revenue question, check the recommendation reason and catalog link, verify blank and off-topic messages, and pass a malformed temporary CSV through the UI.

## Catalog format

Edit `data/dashboards.csv`. It must have exactly these columns:

`dashboard_name, description, department, metrics, keywords, url, owner`

Quote any CSV field that contains commas. The search module validates the header, each row's field count, required values, and absolute HTTP(S) links. Invalid catalog data appears in the UI as a useful catalog error.

## Test by amy
