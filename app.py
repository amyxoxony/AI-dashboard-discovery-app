"""Streamlit interface for the BI Dashboard Discovery Agent."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone

import streamlit as st

from agents import ASSISTANT_DESCRIPTION, get_openai_client, respond
from search import CatalogError, search_dashboards


st.set_page_config(page_title="BI Dashboard Discovery Agent", page_icon="📊", layout="wide")


def render_results(
    results: list[dict[str, str]], *, heading: bool = True, key_prefix: str = "search"
) -> None:
    """Render up to three ranked dashboard results from the shared search contract."""
    if heading:
        st.markdown("#### Recommended dashboards")
    for rank, result in enumerate(results[:3], start=1):
        with st.container(border=True):
            title_col, link_col = st.columns([5, 1])
            with title_col:
                st.markdown(f"**{rank}. {result['dashboard_name']}**")
                st.caption(result["department"])
                st.write(result["reason"])
            with link_col:
                st.link_button(
                    "Open dashboard ↗",
                    result["url"],
                    use_container_width=True,
                    key=f"{key_prefix}_dashboard_link_{rank}",
                )
            st.divider()
            render_feedback(result, key=f"{key_prefix}_feedback_{rank}")


def render_feedback(result: dict[str, str], *, key: str) -> None:
    """Collect a helpful/not-helpful vote and optional note for one recommendation."""
    vote_key = f"{key}_vote"
    submitted_key = f"{key}_submitted"

    if st.session_state.get(submitted_key):
        st.caption("Thanks—your feedback is saved for this session.")
        return

    vote = st.session_state.get(vote_key)
    if vote is None:
        st.caption("Was this recommendation helpful?")
        helpful_col, not_helpful_col, _ = st.columns([1.1, 1.35, 4])
        if helpful_col.button("👍 Helpful", key=f"{key}_helpful"):
            st.session_state[vote_key] = "helpful"
        if not_helpful_col.button("👎 Not helpful", key=f"{key}_not_helpful"):
            st.session_state[vote_key] = "not helpful"
        return

    st.caption(f"You marked this recommendation **{vote}**.")
    reason = st.text_input(
        "Optional: what influenced your rating?",
        key=f"{key}_reason",
        placeholder="For example: the dashboard is for the wrong department",
    )
    if st.button("Submit feedback", key=f"{key}_submit"):
        entries = st.session_state.setdefault("feedback_entries", [])
        entries.append(
            {
                "submitted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "rating": vote,
                "dashboard_name": result["dashboard_name"],
                "department": result["department"],
                "url": result["url"],
                "reason": reason.strip(),
            }
        )
        st.session_state[submitted_key] = True
        st.success("Thanks for helping improve dashboard recommendations.")


def feedback_csv(entries: list[dict[str, str]]) -> str:
    """Format feedback captured in this Streamlit session as CSV for download."""
    output = io.StringIO(newline="")
    fields = ["submitted_at_utc", "rating", "dashboard_name", "department", "url", "reason"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    writer.writerows(entries)
    return output.getvalue()


def render_chat_message(message: dict, index: int) -> None:
    with st.chat_message(message["role"]):
        if message.get("warning"):
            st.warning(message["warning"])
        if message.get("error"):
            st.error(message["content"])
        else:
            st.markdown(message["content"])
            if message.get("recommendations"):
                render_results(
                    message["recommendations"],
                    heading=False,
                    key_prefix=f"chat_{index}",
                )


def close_chat() -> None:
    st.session_state["chat_open"] = False


@st.dialog(
    "BI Dashboard Assistant",
    position="right",
    width=480,
    icon="💬",
    dismissible=True,
    on_dismiss=close_chat,
)
def chatbot_drawer() -> None:
    st.caption(ASSISTANT_DESCRIPTION)
    if get_openai_client() is None:
        st.info(
            "Catalog-based replies work offline. Add an OpenAI API key for model-generated replies; API usage may incur charges."
        )

    history = st.session_state.setdefault("chat_history", [])
    messages_container = st.container(height=480, border=True)
    prompt = st.chat_input("Ask about dashboards, metrics, or teams", key="floating_chat_input")
    if prompt:
        history.append({"role": "user", "content": prompt})
        try:
            answer, recommendations, warning = respond(prompt, history[:-1])
            assistant_message = {
                "role": "assistant",
                "content": answer,
                "recommendations": recommendations,
                "warning": warning or "",
                "error": False,
            }
        except CatalogError as exc:
            assistant_message = {
                "role": "assistant",
                "content": f"Could not load the dashboard catalog: {exc}",
                "recommendations": [],
                "warning": "",
                "error": True,
            }
        history.append(assistant_message)

    with messages_container:
        if not history:
            st.caption("Ask me to find a dashboard, metric, or business area.")
        for index, message in enumerate(history):
            render_chat_message(message, index)

    if st.button("Clear conversation", key="clear_chat"):
        st.session_state["chat_history"] = []
        st.rerun()


st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
      :root { --ink:#111827; --muted:#6b7280; --cyan:#06b6d4; --line:#e5e7eb; --line-strong:#d1d5db; }
      html, body, [class*="css"] {font-family:Inter,ui-sans-serif,system-ui,sans-serif; color:var(--ink);}
      .stApp {background-color:#f3f4f6;
        background-image:linear-gradient(to right,rgba(229,231,235,.30) 1px,transparent 1px),
          linear-gradient(to bottom,rgba(229,231,235,.30) 1px,transparent 1px);
        background-size:20px 20px;}
      .block-container {max-width:1180px; padding-top:1.25rem; padding-bottom:3rem;}
      [data-testid="stHeader"] {background:transparent;}
      .browser-bar {display:flex; align-items:center; gap:8px; padding:10px 14px; margin:0 0 20px;
        background:#fff; border:1px solid var(--line); border-radius:12px; box-shadow:0 1px 3px rgba(0,0,0,.08);}
      .traffic {display:flex; gap:6px; margin-right:8px;}
      .traffic i {display:block; width:10px; height:10px; border-radius:50%;}
      .traffic .red {background:#ff5f57;} .traffic .yellow {background:#febc2e;} .traffic .green {background:#28c840;}
      .browser-tab {font-size:13px; font-weight:600; color:#111827; padding:6px 10px; border:1px solid var(--line);
        border-bottom:2px solid var(--cyan); border-radius:7px 7px 0 0; background:#fff;}
      .browser-url {flex:1; color:#6b7280; background:#f9fafb; border:1px solid var(--line);
        border-radius:6px; padding:7px 10px; font:11px 'JetBrains Mono',monospace;}
      .hero {padding:28px 32px; border:1px solid var(--line); border-radius:12px; background:#fff;
        color:var(--ink); margin-bottom:24px; box-shadow:0 1px 3px rgba(0,0,0,.1);}
      .hero .eyebrow {display:inline-flex; align-items:center; gap:7px; padding:5px 9px; border-radius:4px;
        background:#ecfeff; color:#0e7490; font:600 10px 'JetBrains Mono',monospace;
        letter-spacing:.08em; text-transform:uppercase; margin-bottom:14px;}
      .hero .eyebrow:before {content:''; width:6px; height:6px; border-radius:50%; background:var(--cyan);}
      .hero h1 {color:var(--ink); font-size:clamp(2.3rem,5vw,3.5rem); font-weight:600;
        letter-spacing:-.055em; line-height:.98; margin:0 0 12px;}
      .hero p {color:var(--muted); font-size:1rem; margin-bottom:0; max-width:720px;}
      h2,h3,h4 {color:var(--ink); letter-spacing:-.025em; font-weight:600;}
      [data-testid="stCaptionContainer"] {color:var(--muted); font:11px 'JetBrains Mono',monospace;}
      div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:8px; border-color:var(--line);
        background:#fff; box-shadow:0 1px 3px rgba(0,0,0,.08); padding:.15rem .3rem;
        transition:box-shadow .18s ease,border-color .18s ease;}
      div[data-testid="stVerticalBlockBorderWrapper"]:hover {border-color:var(--cyan);
        box-shadow:0 3px 12px rgba(6,182,212,.10);}
      .stTextInput input {border-radius:7px; border-color:var(--line-strong); min-height:3rem; background:#fff;}
      .stTextInput input:focus {border-color:var(--cyan); box-shadow:0 0 0 2px rgba(6,182,212,.14);}
      .stButton > button {border-radius:7px; border:1px solid var(--line-strong); color:#374151;
        background:#fff; font-weight:600; min-height:2.65rem; transition:all .15s ease;}
      .stButton > button:hover {border-color:var(--cyan); color:#0e7490; background:#ecfeff;}
      .stFormSubmitButton > button,button[kind="primary"] {border:1px solid var(--cyan); border-radius:7px;
        background:var(--cyan); color:#fff; font-weight:600; min-height:2.8rem; box-shadow:0 1px 3px rgba(0,0,0,.1);}
      .stFormSubmitButton > button:hover,button[kind="primary"]:hover {border-color:#0891b2; background:#0891b2;
        color:#fff; box-shadow:0 3px 10px rgba(6,182,212,.2);}
      [data-testid="stLinkButton"] a {border-radius:7px; border-color:#a5f3fc; color:#0e7490;
        font-weight:600; background:#ecfeff;}
      [data-testid="stLinkButton"] a:hover {border-color:var(--cyan); background:#cffafe;}
      [data-testid="stChatMessage"] {border:1px solid var(--line); border-radius:8px; padding:.35rem .7rem; background:#fff;}
      [data-testid="stChatInput"] textarea {border-radius:7px; border-color:var(--line-strong);}
      div.st-key-open_chat {position:fixed !important; right:1.35rem !important;
        bottom:1.25rem !important; z-index:1000;}
      div.st-key-open_chat button {width:3.5rem; height:3.5rem; padding:0; border-radius:50%;
        box-shadow:0 4px 14px rgba(6,182,212,.28); font-size:1.3rem;}
      [data-testid="stSidebar"] {background:#fff; border-right:1px solid var(--line);}
      [data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 {font-size:14px;}
      [data-testid="stExpander"] {border:1px solid var(--line); border-radius:8px; background:#fff;}
      hr {border-color:var(--line);}
      ::-webkit-scrollbar {width:10px; height:10px;}
      ::-webkit-scrollbar-thumb {background:#d1d5db; border:2px solid #f3f4f6; border-radius:8px;}
      ::-webkit-scrollbar-thumb:hover {background:#9ca3af;}
      @media (max-width:700px) { .block-container {padding:1rem 1rem 2rem;} .hero {padding:22px 20px;}
        .hero h1 {font-size:2.25rem;} .browser-url {font-size:9px;} }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="browser-bar"><span class="traffic"><i class="red"></i><i class="yellow"></i>'
    '<i class="green"></i></span><span class="browser-tab">▦ Dashboard Discovery</span>'
    '<span class="browser-url">workspace.bi/dashboard-discovery</span></div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero"><span class="eyebrow">Your BI search assistant</span>'
    '<h1>Find the right dashboard</h1>'
    '<p>Describe the business question you need to answer. I’ll surface dashboards that may help.</p></div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("About this demo")
    st.write("Search dashboards or chat with a catalog-focused assistant.")
    ai_enabled = get_openai_client() is not None
    st.caption("AI replies enabled" if ai_enabled else "Offline catalog replies · no API key needed")
    st.divider()
    st.caption("Dashboard links and records are examples for this demo.")

st.markdown("**Try a question**")
examples = [
    "Where can I see revenue by region?",
    "Which dashboard tracks marketing campaigns?",
    "I need to understand customer churn and retention.",
]
example_cols = st.columns(len(examples))
for index, example in enumerate(examples):
    if example_cols[index].button(example, use_container_width=True, key=f"example_{index}"):
        st.session_state["query_input"] = example
        st.session_state.pop("search_state", None)

with st.form("discovery_form"):
    query = st.text_input(
        "What are you trying to understand?",
        placeholder="For example: I need to track sales performance by region",
        key="query_input",
    )
    submitted = st.form_submit_button("Find dashboards", type="primary")

if submitted:
    if not query.strip():
        st.session_state["search_state"] = {"status": "blank"}
    else:
        run_id = st.session_state.get("search_run_id", 0) + 1
        st.session_state["search_run_id"] = run_id
        try:
            recommendations = search_dashboards(query.strip())
        except CatalogError as exc:
            st.session_state["search_state"] = {"status": "catalog_error", "message": str(exc)}
        else:
            st.session_state["search_state"] = {
                "status": "results" if recommendations else "no_matches",
                "results": recommendations,
                "run_id": run_id,
            }

search_state = st.session_state.get("search_state")
if search_state:
    if search_state["status"] == "blank":
        st.info("Enter a business question to search for dashboards.")
    elif search_state["status"] == "catalog_error":
        st.error(f"Could not load the dashboard catalog: {search_state['message']}")
    elif search_state["status"] == "no_matches":
        st.info("No dashboards matched that question. Try a metric, team, or business area.")
    else:
        render_results(
            search_state["results"],
            key_prefix=f"search_{search_state['run_id']}",
        )

if st.button("💬", type="primary", key="open_chat", help="Open the BI Dashboard Assistant"):
    st.session_state["chat_open"] = True
if st.session_state.get("chat_open"):
    chatbot_drawer()

st.divider()
feedback_entries = st.session_state.get("feedback_entries", [])
if feedback_entries:
    with st.expander(f"Feedback captured in this session ({len(feedback_entries)})"):
        st.caption("Feedback is held in this browser session. Download it before closing or refreshing the app.")
        st.download_button(
            "Download feedback CSV",
            data=feedback_csv(feedback_entries),
            file_name="dashboard_recommendation_feedback.csv",
            mime="text/csv",
            key="download_feedback_csv",
        )

with st.expander("About the search and chatbot"):
    st.write(
        "Dashboard search and the single chatbot are grounded in the local catalog. Without an API key, replies use "
        "deterministic catalog logic. With OPENAI_API_KEY configured, the chatbot uses the OpenAI Responses API to "
        "write a conversational reply from the retrieved catalog matches. Specialist coding agents are used during "
        "development in Codex; they are not separate chatbots on this website."
    )
