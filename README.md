# BI Dashboard Discovery Agent

A Streamlit demo that recommends BI dashboards from a catalog based on a user's business question. The Modern SaaS interface uses a pale blue and teal palette, and search works locally without an API key.

## Features

- Deterministic, offline search with a sample dashboard catalog.
- Up to three ranked recommendations with department, catalog-based reason, and link.
- Clear messages for blank requests, no matches, and invalid catalog data.
- CSV validation for the seven required columns and malformed row widths, including quoted commas.
- One chatbot that answers from the dashboard catalog.
- Helpful/not-helpful votes and optional comments on each recommendation.
- Downloadable CSV of feedback captured in the current Streamlit session.
- Optional model-generated replies through the OpenAI Responses API; catalog search and offline replies still work without an API key.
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

Open the local URL printed by Streamlit, usually `http://localhost:8501`. Search and catalog-based chat replies work without an API key.

## Floating chatbot

Click the floating **💬** button in the bottom-right corner to open the BI Dashboard Assistant in a right-side panel. Close it with the **X**, by clicking outside, or by pressing Escape. Enter a question in the panel to find dashboards. The chatbot uses the catalog; it does not query live dashboards or report actual metric values.

Without an API key, it responds using deterministic catalog logic. To enable model-generated replies locally, set the environment variables before starting Streamlit:

```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="gpt-6.2-sol"
streamlit run app.py
```

On Windows PowerShell:

```powershell
$env:OPENAI_API_KEY = "your-api-key"
$env:OPENAI_MODEL = "gpt-6.2-sol"
streamlit run app.py
```

For the deployed app, add `OPENAI_API_KEY` and optionally `OPENAI_MODEL` in the app's Streamlit Community Cloud Secrets settings. Never commit a real API key. OpenAI API usage may incur charges. The app sends the question and matching catalog records to the model, with response storage disabled.

## Recommendation feedback

Each recommendation card has **Helpful** and **Not helpful** buttons and an optional comment. Feedback stays in the current Streamlit browser session and can be downloaded as a CSV before that session ends. This demo does not store feedback permanently or combine feedback across users; connect a persistent database before using feedback for shared analytics.

## Development agents

Codex can use separate coding agents for independent development tasks, such as frontend, backend, research, or review. These agents work during development and are coordinated in Codex; they are not separate chatbots in the deployed website.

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
