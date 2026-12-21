"""Web page for the scheme finder, built with Streamlit.

Run locally:   streamlit run app.py
It reuses the same LangGraph agent and rules engine as the command-line app.
"""

import streamlit as st

from scheme_finder.agent import build_graph
from scheme_finder.i18n import choice_label, t
from scheme_finder.profile import FIELDS, question_text
from scheme_finder.retriever import KeywordRetriever
from scheme_finder.rules import evaluate_all
from scheme_finder.schemes import get_scheme, load_schemes

st.set_page_config(
    page_title="Sarkari Scheme Finder",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --navy: #12324a;
        --navy-2: #1b4965;
        --saffron: #f39a32;
        --green: #158567;
        --cream: #f7f8f5;
        --ink: #18242f;
        --muted: #667985;
        --line: #dfe7e3;
        --white: #ffffff;
    }

    html, body, [class*="css"] {
        font-family: "Segoe UI", "Noto Sans Devanagari", sans-serif;
    }

    .stApp {
        background:
            radial-gradient(circle at 92% 4%, rgba(243, 154, 50, 0.10), transparent 19rem),
            linear-gradient(145deg, #f9faf7 0%, #f3f7f4 100%);
        color: var(--ink);
    }

    [data-testid="stSidebar"] {
        background: var(--navy);
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }

    [data-testid="stSidebar"] * {
        color: #edf5f7;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label {
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 12px;
        padding: 11px 13px;
        margin: 5px 0;
        transition: 160ms ease;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked),
    [data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] {
        background: linear-gradient(135deg, rgba(243, 154, 50, 0.24), rgba(21, 133, 103, 0.22));
        border-color: rgba(243, 154, 50, 0.82);
        box-shadow: 0 5px 16px rgba(5, 20, 32, 0.18);
        font-weight: 700;
    }

    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        font-size: 0.82rem;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: #b9ccd5;
        font-weight: 700;
    }

    [data-testid="stSidebar"] [data-testid="stButton"] button {
        width: 100%;
        min-height: 48px;
        margin-top: 10px;
        border: 1px solid rgba(255, 255, 255, 0.16);
        border-radius: 12px;
        color: #ffffff;
        background: rgba(255, 255, 255, 0.08);
        box-shadow: none;
    }

    [data-testid="stSidebar"] [data-testid="stButton"] button:hover {
        border-color: var(--saffron);
        background: rgba(243, 154, 50, 0.18);
    }

    .block-container {
        max-width: 1180px;
        padding-top: 2.2rem;
        padding-bottom: 3rem;
    }

    h1 {
        color: var(--navy) !important;
        font-size: clamp(2rem, 4vw, 3.15rem) !important;
        line-height: 1.08 !important;
        letter-spacing: -0.035em;
        margin-bottom: 0.35rem !important;
    }

    [data-testid="stCaptionContainer"] {
        color: var(--muted);
        font-size: 1.05rem;
        margin-bottom: 1.25rem;
    }

    [data-testid="stTabs"] [role="tablist"] {
        gap: 8px;
        border-bottom: 1px solid var(--line);
        margin-bottom: 1.25rem;
    }

    [data-testid="stTabs"] [role="tab"] {
        border: 0;
        border-radius: 10px 10px 0 0;
        color: var(--muted);
        padding: 0.75rem 1rem;
    }

    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        color: var(--navy);
        background: #edf4f1;
        box-shadow: inset 0 -3px 0 var(--green);
        font-weight: 700;
    }

    [data-testid="stForm"] {
        background: var(--white);
        border: 1px solid var(--line);
        border-radius: 18px;
        padding: 1.35rem 1.5rem;
        box-shadow: 0 10px 28px rgba(18, 50, 74, 0.07);
    }

    [data-testid="stForm"] [data-testid="stTextArea"] textarea,
    [data-testid="stTextInput"] input {
        border-radius: 12px;
        border: 1px solid #cbd8d3;
        background: #fbfcfa;
        min-height: 48px;
    }

    [data-testid="stForm"] [data-testid="stTextArea"] textarea:focus,
    [data-testid="stTextInput"] input:focus {
        border-color: var(--green);
        box-shadow: 0 0 0 3px rgba(21, 133, 103, 0.10);
    }

    [data-testid="stForm"] [role="radiogroup"] {
        gap: 8px;
    }

    [data-testid="stForm"] [role="radiogroup"] label {
        border: 1px solid var(--line);
        border-radius: 10px;
        padding: 9px 12px;
        background: #fbfcfa;
    }

    [data-testid="stForm"] [role="radiogroup"] label:has(input:checked),
    [data-testid="stForm"] [role="radiogroup"] label[data-selected="true"] {
        border-color: var(--green);
        background: #edf7f3;
    }

    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button {
        border-radius: 11px;
        border: 0;
        min-height: 44px;
        padding: 0.55rem 1.25rem;
        background: var(--navy);
        color: #ffffff;
        font-weight: 700;
        box-shadow: 0 6px 16px rgba(18, 50, 74, 0.14);
        transition: transform 150ms ease, background 150ms ease;
    }

    [data-testid="stButton"] button:hover,
    [data-testid="stFormSubmitButton"] button:hover {
        background: var(--navy-2);
        border: 0;
        color: #ffffff;
        transform: translateY(-1px);
    }

    [data-testid="stExpander"] {
        border: 1px solid var(--line);
        border-radius: 14px;
        background: var(--white);
        overflow: hidden;
        margin-bottom: 10px;
        box-shadow: 0 5px 16px rgba(18, 50, 74, 0.05);
    }

    [data-testid="stExpander"] summary {
        font-weight: 700;
        color: var(--navy);
        padding: 0.2rem 0.1rem;
    }

    [data-testid="stExpander"] [data-testid="stMarkdownContainer"] {
        color: var(--ink);
    }

    [data-testid="stAlert"] {
        border: 0;
        border-left: 4px solid var(--green);
        border-radius: 12px;
        background: #edf7f3;
    }

    [data-testid="stAlert"][kind="warning"] {
        border-left-color: var(--saffron);
        background: #fff7e9;
    }

    [data-testid="stLinkButton"] a {
        background: var(--green);
        color: #ffffff;
        border: 0;
        border-radius: 10px;
        font-weight: 700;
    }

    [data-testid="stProgress"] [role="progressbar"] {
        background: #e7eeea;
        border-radius: 999px;
    }

    [data-testid="stProgress"] [role="progressbar"] > div {
        background: linear-gradient(90deg, var(--green), #45a98c);
        border-radius: 999px;
    }

    .search-card {
        background: var(--white);
        border: 1px solid var(--line);
        border-left: 4px solid var(--saffron);
        border-radius: 14px;
        padding: 1rem 1.15rem;
        margin: 0.6rem 0;
        box-shadow: 0 5px 16px rgba(18, 50, 74, 0.05);
    }

    .search-card strong {
        color: var(--navy);
        font-size: 1.05rem;
    }

    .section-kicker {
        color: var(--green);
        font-size: 0.78rem;
        font-weight: 800;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        margin-bottom: 0.25rem;
    }

    @media (max-width: 768px) {
        .block-container {
            padding: 1.25rem 0.8rem 2rem;
        }
        [data-testid="stForm"] {
            padding: 1rem;
        }
        [data-testid="stTabs"] [role="tab"] {
            font-size: 0.86rem;
            padding: 0.65rem 0.75rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_graph():
    return build_graph()


@st.cache_resource
def get_retriever():
    return KeywordRetriever()

st.sidebar.markdown(
    '<div style="margin:.15rem 0 1.35rem;padding-bottom:1.15rem;border-bottom:1px solid rgba(255,255,255,.14);">'
    '<div style="font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;color:#9fb4bf;font-weight:800;">'
    'Sarkari services</div>'
    '<div style="margin-top:.38rem;font-size:1.12rem;font-weight:800;line-height:1.25;color:#ffffff;">'
    'Scheme Finder</div></div>',
    unsafe_allow_html=True,
)

lang = "hi" if st.sidebar.radio("Language / भाषा", ["English", "हिंदी"]) == "हिंदी" else "en"
if st.sidebar.button(t("restart", lang)):
    st.session_state.pop("agent", None)
    st.rerun()

st.sidebar.markdown(
    '<div style="margin-top:1.25rem;padding-top:1.15rem;border-top:1px solid rgba(255,255,255,.14);">'
    '<div style="display:flex;align-items:center;gap:.7rem;padding:.35rem 0;">'
    '<div style="width:38px;height:38px;border-radius:10px;display:grid;place-items:center;'
    'background:linear-gradient(135deg,#f39a32 0%,#f39a32 33%,#fff 33%,#fff 66%,#158567 66%);'
    'box-shadow:0 5px 14px rgba(5,20,32,.22);font-size:0;color:transparent;">🇮🇳</div>'
    '<div><div style="font-size:.72rem;letter-spacing:.11em;text-transform:uppercase;'
    'color:#91a8b4;font-weight:800;">Government services</div>'
    '<div style="margin-top:.15rem;font-size:.92rem;font-weight:700;color:#f3f7f8;">'
    'Central schemes</div></div></div></div>',
    unsafe_allow_html=True,
)

st.title(t("title", lang))
st.caption(t("tagline", lang))

BADGE = {"eligible": "🟢", "maybe": "🟡", "not_eligible": "🔴"}


def show_results(profile: dict) -> None:
    # Re-run the rules here so switching language translates the results too
    results = evaluate_all(load_schemes(), profile, lang)
    for r in results:
        with st.expander(f"{BADGE[r['status']]} {t(r['status'], lang)}: {r['name']}",
                         expanded=r["status"] == "eligible"):
            st.write(f"**{t('benefit', lang)}:** {r['benefit']}")
            for m in r["met"]:
                st.write(f"✅ {m}")
            for f in r["failed"]:
                st.write(f"❌ {f}")
            if r["unknown_fields"]:
                st.write(f"❔ {t('unknown', lang)}: " + ", ".join(question_text(f, lang) for f in r["unknown_fields"]))
            if r["status"] != "not_eligible":
                st.write(f"**{t('documents', lang)}:** " + ", ".join(r["documents"]))
                for c in r["manual_checks"]:
                    st.write(f"⚠️ {c}")
                st.link_button(t("apply", lang), r["link"])
    st.info(t("disclaimer", lang))


def answer_widget(field: str):
    """Show the right input for the question and return the answer as text."""
    spec = FIELDS[field]
    label = question_text(field, lang)
    if spec["type"] == "bool":
        options = ["yes", "no", "skip"]
        names = {"yes": t("yes", lang), "no": t("no", lang), "skip": t("dont_know", lang)}
        return st.radio(label, options, format_func=names.get, key=f"ans_{field}")
    if spec["type"] == "choice":
        options = spec["choices"] + ["skip"]
        return st.radio(label, options, key=f"ans_{field}",
                        format_func=lambda v: t("dont_know", lang) if v == "skip" else choice_label(v, lang))
    return st.text_input(label, key=f"ans_{field}", help=t("dont_know", lang) + ": skip")


check_tab, search_tab = st.tabs([t("tab_check", lang), t("tab_search", lang)])

with check_tab:
    agent = st.session_state.get("agent")
    if agent is None:
        with st.form("intro"):
            intro = st.text_area(t("intro_label", lang), placeholder=t("intro_hint", lang))
            if st.form_submit_button(t("start", lang)):
                st.session_state.agent = get_graph().invoke(
                    {"profile": {}, "lang": lang, "user_message": intro.strip() or None})
                st.rerun()
    elif not agent.get("done"):
        profile = agent["profile"]
        eligible_now = sum(r["status"] == "eligible" for r in evaluate_all(load_schemes(), profile))
        st.caption(t("answered", lang, n=len(profile)) + "  ·  " + t("so_far", lang, n=eligible_now))
        st.progress(min(len(profile) / 8, 1.0))
        if agent.get("error"):
            st.warning(t("retry", lang))
        with st.form(f"q_{agent['pending_field']}"):
            answer = answer_widget(agent["pending_field"])
            if st.form_submit_button(t("next", lang)):
                st.session_state.agent = get_graph().invoke(
                    {**agent, "lang": lang, "user_message": str(answer or "skip")})
                st.rerun()
    else:
        st.subheader(t("results", lang))
        st.success(t("summary", lang, n=sum(r["status"] == "eligible"
                                           for r in evaluate_all(load_schemes(), agent["profile"]))))
        show_results(agent["profile"])

with search_tab:
    query = st.text_input(t("search_label", lang), placeholder=t("search_hint", lang))
    if query:
        hits = get_retriever().search(query, k=5)
        if not hits:
            st.write(t("no_match", lang))
        for hit in hits:
            scheme = get_scheme(hit["id"])
            st.markdown(
                f'<div class="search-card"><strong>{scheme["name"][lang]}</strong>'
                f'<br><span>{scheme["benefit"][lang]}</span>'
                f'<br><a href="{scheme["link"]}" target="_blank">{scheme["link"]}</a></div>',
                unsafe_allow_html=True,
            )
