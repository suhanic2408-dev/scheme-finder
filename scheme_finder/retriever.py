"""Search schemes by meaning or keywords: "pension for old age", "बेटी की पढ़ाई".

Three interchangeable backends, all with the same .search(query, k) method:

    keyword  (default) pure-Python TF-IDF. No installs, used in tests and CI.
    chroma   local vector database on disk. pip install chromadb
    pgvector Postgres + pgvector extension. pip install "psycopg[binary]" pgvector sentence-transformers

Choose with the SCHEME_FINDER_RETRIEVER environment variable.
Search only *finds* candidate schemes. Eligibility is always decided by rules.py.
"""

import math
import os
import re
from collections import Counter

from .schemes import load_schemes

EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # 384 dims, handles Hindi
EMBED_DIM = 384


def scheme_text(scheme: dict) -> str:
    """Everything searchable about a scheme, in both languages."""
    return " ".join([scheme["name"]["en"], scheme["name"]["hi"], scheme["description"],
                     scheme["benefit"]["en"], scheme["benefit"]["hi"]])


STOPWORDS = {"for", "the", "to", "of", "and", "in", "is", "or", "with", "my", "me", "i",
             "की", "के", "का", "में", "और", "से", "को", "है", "लिए"}


def tokenize(text: str) -> list[str]:
    # The range \u0900-\u097F is the Devanagari block, so Hindi words (with their vowel signs) stay whole.
    words = re.findall(r"[a-z0-9\u0900-\u097F]+", text.lower())
    return [w for w in words if len(w) > 1 and w not in STOPWORDS]


class KeywordRetriever:
    """TF-IDF with cosine similarity, written out so it is easy to explain."""

    def __init__(self, schemes: list[dict] | None = None):
        self.schemes = schemes or load_schemes()
        docs = [Counter(tokenize(scheme_text(s))) for s in self.schemes]
        n = len(docs)
        df = Counter(word for doc in docs for word in doc)
        self.idf = {w: math.log((1 + n) / (1 + c)) + 1 for w, c in df.items()}
        self.vectors = [self._vector(doc) for doc in docs]

    def _vector(self, counts: Counter) -> dict:
        vec = {w: c * self.idf.get(w, 0.0) for w, c in counts.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {w: v / norm for w, v in vec.items()}

    def search(self, query: str, k: int = 3) -> list[dict]:
        q = self._vector(Counter(tokenize(query)))
        scored = []
        for scheme, vec in zip(self.schemes, self.vectors):
            score = sum(q[w] * vec.get(w, 0.0) for w in q)
            if score > 0:
                scored.append({"id": scheme["id"], "name": scheme["name"]["en"], "score": round(score, 3)})
        return sorted(scored, key=lambda r: -r["score"])[:k]


def _embedder():
    from sentence_transformers import SentenceTransformer  # optional dependency
    return SentenceTransformer(EMBED_MODEL)


class ChromaRetriever:
    """Local vector store, saved in ./.chroma. Uses the same multilingual model as pgvector."""

    def __init__(self, path: str = ".chroma"):
        import chromadb  # optional dependency
        self.schemes = load_schemes()
        self.model = _embedder()
        self.collection = chromadb.PersistentClient(path=path).get_or_create_collection(
            "schemes", metadata={"hnsw:space": "cosine"})
        texts = [scheme_text(s) for s in self.schemes]
        # upsert makes this safe to run every time
        self.collection.upsert(ids=[s["id"] for s in self.schemes], documents=texts,
                               embeddings=self.model.encode(texts, normalize_embeddings=True).tolist(),
                               metadatas=[{"name": s["name"]["en"]} for s in self.schemes])

    def search(self, query: str, k: int = 3) -> list[dict]:
        emb = self.model.encode([query], normalize_embeddings=True).tolist()
        res = self.collection.query(query_embeddings=emb, n_results=k)
        # with cosine space, distance = 1 - similarity
        return [{"id": i, "name": m["name"], "score": round(1 - d, 3)}
                for i, m, d in zip(res["ids"][0], res["metadatas"][0], res["distances"][0])]


class PgVectorRetriever:
    """Postgres + pgvector. Start a database with: docker compose up -d"""

    def __init__(self, dsn: str | None = None):
        import psycopg  # optional dependency
        from pgvector.psycopg import register_vector

        self.dsn = dsn or os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/schemes")
        self.model = _embedder()
        self.conn = psycopg.connect(self.dsn, autocommit=True)
        self.conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self.conn)
        self.conn.execute(f"""CREATE TABLE IF NOT EXISTS schemes (
            id text PRIMARY KEY, name text, content text, embedding vector({EMBED_DIM}))""")
        self.index()

    def index(self):
        schemes = load_schemes()
        texts = [scheme_text(s) for s in schemes]
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        with self.conn.cursor() as cur:
            for s, text, emb in zip(schemes, texts, embeddings):
                cur.execute("""INSERT INTO schemes (id, name, content, embedding) VALUES (%s, %s, %s, %s)
                               ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name,
                               content = EXCLUDED.content, embedding = EXCLUDED.embedding""",
                            (s["id"], s["name"]["en"], text, emb))

    def search(self, query: str, k: int = 3) -> list[dict]:
        emb = self.model.encode([query], normalize_embeddings=True)[0]
        # <=> is pgvector's cosine distance operator, so 1 - distance = similarity
        rows = self.conn.execute(
            "SELECT id, name, 1 - (embedding <=> %s) AS score FROM schemes ORDER BY embedding <=> %s LIMIT %s",
            (emb, emb, k)).fetchall()
        return [{"id": r[0], "name": r[1], "score": round(float(r[2]), 3)} for r in rows]


def get_retriever(backend: str | None = None):
    backend = backend or os.getenv("SCHEME_FINDER_RETRIEVER", "keyword")
    if backend == "pgvector":
        return PgVectorRetriever()
    if backend == "chroma":
        return ChromaRetriever()
    return KeywordRetriever()
