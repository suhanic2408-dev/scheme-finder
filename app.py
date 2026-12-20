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

st.set_page_config(page_title="Sarkari Scheme Finder", page_icon="🇮🇳")


@st.cache_resource
def get_graph():
    return build_graph()


@st.cache_resource
def get_retriever():
    return KeywordRetriever()


lang = "hi" if st.sidebar.radio("Language / भाषा", ["English", "हिंदी"]) == "हिंदी" else "en"
if st.sidebar.button(t("restart", lang)):
    st.session_state.pop("agent", None)
    st.rerun()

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
            st.markdown(f"**{scheme['name'][lang]}**  \n{scheme['benefit'][lang]}  \n[{scheme['link']}]({scheme['link']})")
