"""Streamlit interface for the BI Dashboard Discovery Agent."""

from __future__ import annotations

import streamlit as st

from search import CatalogError, search_dashboards


st.set_page_config(page_title="BI Dashboard Discovery Agent", page_icon="📊", layout="wide")


def render_results(results: list[dict[str, str]]) -> None:
    """Render up to three ranked dashboard results from the shared search contract."""
    st.markdown("#### Recommended dashboards")
    for rank, result in enumerate(results[:3], start=1):
        with st.container(border=True):
            title_col, link_col = st.columns([5, 1])
            with title_col:
                st.markdown(f"**{rank}. {result['dashboard_name']}**")
                st.caption(result["department"])
                st.write(result["reason"])
            with link_col:
                st.link_button("Open dashboard ↗", result["url"], use_container_width=True)


st.markdown(
    """
    <style>
      :root { --ink:#172b4d; --muted:#65758b; --blue:#3478f6; --teal:#17a99a; --line:#e6edf5; }
      .block-container {max-width:1120px; padding-top:2rem; padding-bottom:3rem;}
      .hero {padding:1.7rem 2rem; border:1px solid #dceaff; border-radius:22px;
        background:linear-gradient(115deg,#f1f7ff 0%,#f8fbff 60%,#eafaf8 100%);
        color:var(--ink); margin-bottom:1.5rem; box-shadow:0 8px 28px rgba(43,91,147,.06);}
      .hero .eyebrow {display:inline-block; padding:.32rem .65rem; border-radius:999px;
        background:#e3efff; color:#2862b9; font-size:.76rem; font-weight:700;
        letter-spacing:.04em; text-transform:uppercase; margin-bottom:.65rem;}
      .hero h1 {color:var(--ink); font-size:2.15rem; line-height:1.15; margin:.1rem 0 .55rem;}
      .hero p {color:var(--muted); font-size:1.02rem; margin-bottom:0;}
      h2,h3,h4 {color:var(--ink); letter-spacing:-.02em;}
      [data-testid="stCaptionContainer"] {color:var(--muted);}
      div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:16px; border-color:var(--line);
        background:#fff; box-shadow:0 5px 18px rgba(23,43,77,.045); padding:.15rem .3rem;
        transition:box-shadow .18s ease,border-color .18s ease;}
      div[data-testid="stVerticalBlockBorderWrapper"]:hover {border-color:#c9dcfb;
        box-shadow:0 9px 24px rgba(43,91,147,.09);}
      .stTextInput input {border-radius:12px; border-color:#d9e3ef; min-height:3rem; background:#fff;}
      .stTextInput input:focus {border-color:var(--blue); box-shadow:0 0 0 2px rgba(52,120,246,.12);}
      .stButton > button {border-radius:12px; border:1px solid var(--line); color:#31435d;
        background:#fff; font-weight:600; min-height:2.8rem; transition:all .15s ease;}
      .stButton > button:hover {border-color:#b9d0f5; color:#225fca; background:#f7faff;}
      .stFormSubmitButton > button,button[kind="primary"] {border:0; border-radius:12px;
        background:linear-gradient(100deg,#3478f6,#2869df); color:white; font-weight:700;
        min-height:2.9rem; box-shadow:0 5px 14px rgba(52,120,246,.2);}
      .stFormSubmitButton > button:hover,button[kind="primary"]:hover {background:linear-gradient(100deg,#2869df,#1f59c2);
        color:white; box-shadow:0 7px 18px rgba(52,120,246,.27);}
      [data-testid="stLinkButton"] a {border-radius:11px; border-color:#dce8f8; color:#2869df;
        font-weight:650; background:#f7faff;}
      [data-testid="stLinkButton"] a:hover {border-color:#b9d0f5; background:#edf5ff;}
      [data-testid="stSidebar"] {background:#f8faff; border-right:1px solid var(--line);}
      [data-testid="stExpander"] {border:1px solid var(--line); border-radius:14px; background:white;}
      hr {border-color:var(--line);}
      @media (max-width:700px) { .block-container {padding:1rem 1rem 2rem;} .hero {padding:1.3rem;}
        .hero h1 {font-size:1.7rem;} }
    </style>
    """,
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
    st.write("Searches the dashboard catalog and returns up to three recommendations.")
    st.caption("Local search works without an API key.")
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
        # Set the input before its widget is created on the next rerun.
        st.session_state["query_input"] = example

with st.form("discovery_form"):
    query = st.text_input(
        "What are you trying to understand?",
        placeholder="For example: I need to track sales performance by region",
        key="query_input",
    )
    submitted = st.form_submit_button("Find dashboards", type="primary")

if submitted:
    if not query.strip():
        st.info("Enter a business question to search for dashboards.")
    else:
        try:
            recommendations = search_dashboards(query.strip())
        except CatalogError as exc:
            st.error(f"Could not load the dashboard catalog: {exc}")
        else:
            if not recommendations:
                st.info("No dashboards matched that question. Try a metric, team, or business area.")
            else:
                render_results(recommendations)

st.divider()
with st.expander("About the catalog search"):
    st.write(
        "The app ranks catalog entries using a local search path. It does not require an API key. "
        "Recommendations and reasons are derived from the catalog."
    )
