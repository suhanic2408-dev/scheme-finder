import asyncio

import pytest

from scheme_finder.retriever import KeywordRetriever


@pytest.mark.parametrize("query,expected", [
    ("pension for old age", "atal_pension"),
    ("free gas cylinder for cooking", "pm_ujjwala"),
    ("loan to start a new business", "stand_up_india"),
    ("scholarship for college", "post_matric_sc"),
    ("बेटी की पढ़ाई", "sukanya_samriddhi"),
    ("पक्का घर", "pmay_urban"),
])
def test_keyword_search_top_hit(query, expected):
    assert KeywordRetriever().search(query, k=1)[0]["id"] == expected


def test_search_with_no_match_returns_empty():
    assert KeywordRetriever().search("zzzz qqqq") == []


def test_mcp_tools():
    mcp_server = pytest.importorskip("scheme_finder.mcp_server")
    tools = asyncio.run(mcp_server.server.list_tools())
    assert {t.name for t in tools} >= {"find_schemes", "check_eligibility"}

    out = mcp_server.check_eligibility({"age": 75, "favourite_colour": "blue"})
    assert out["ignored_keys"] == ["favourite_colour"]
    assert out["next_question"]["field"]
    statuses = {r["id"]: r["status"] for r in out["results"]}
    assert statuses["ayushman_senior"] == "eligible"

    assert mcp_server.find_schemes("pension")[0]["id"] in {"atal_pension", "pm_sym"}


def test_chroma_backend_with_fake_embeddings(monkeypatch, tmp_path):
    """Checks the Chroma wiring. Skipped unless chromadb is installed (it is optional)."""
    pytest.importorskip("chromadb")
    from scheme_finder import retriever

    class FakeModel:
        # Bag-of-words vector over a tiny vocabulary: enough to test storage and querying
        vocab = ["pension", "house", "gas", "loan", "scholarship", "farmer", "girl", "account", "health", "worker"]

        def encode(self, texts, normalize_embeddings=True):
            import numpy as np
            rows = [[t.lower().count(w) + 0.01 for w in self.vocab] for t in texts]
            arr = np.array(rows, dtype=float)
            return arr / np.linalg.norm(arr, axis=1, keepdims=True)

    monkeypatch.setattr(retriever, "_embedder", lambda: FakeModel())
    r = retriever.ChromaRetriever(path=str(tmp_path / "chroma"))
    assert r.search("free gas", k=1)[0]["id"] == "pm_ujjwala"
