# Sarkari Scheme Finder

Find the Indian government schemes a person can apply for, by answering a few simple questions in **English or Hindi**.

## The problem

India runs hundreds of welfare schemes: pensions, scholarships, free LPG connections, health cover, housing help and business loans. Most eligible people never hear about the schemes they qualify for, and the rules are spread across many websites in dense official language.

This project asks a person only the questions that matter for them, then tells them, for every scheme:

- **Eligible / Maybe / Not eligible**, with the exact reason
- the **benefit**, the **documents** to keep ready, and the **official link** to apply

It covers 10 central schemes: PM-KISAN, PM Ujjwala 2.0, Atal Pension Yojana, PM Shram Yogi Maan-dhan, Ayushman Bharat for 70+, PM Awas Yojana Urban 2.0, Sukanya Samriddhi, Stand-Up India, PM Jan Dhan and the Post Matric Scholarship for SC students. Rules were checked against official pages on 2026-12-20, and each scheme in `data/schemes.json` records its source.

## Demo

```text
$ python -m scheme_finder
Tell me about yourself in one line (or press Enter to skip):
> I am a 66 year old farmer from a village
Gender? (male / female / other)
> male
Social category? (general / obc / sc / st)
> obc
Do you have a bank or post office savings account?
> yes
Do you (or anyone in your family) pay income tax?
> no
Does your family own farm land in its name?
> yes
...
[ELIGIBLE] PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)
  Benefit: Rs 6,000 a year in three instalments of Rs 2,000, paid to the bank account.
  + Meets: Works as a farmer
  + Meets: Family owns cultivable land in its name
  Documents: Aadhaar card, Land ownership records, Bank account linked with Aadhaar
  Apply / details: https://pmkisan.gov.in/
```

Hindi: `python -m scheme_finder --lang hi` (answers like "हाँ", "महिला", "2.5 लाख" are understood).

**Web page:** `streamlit run app.py` opens the same finder in the browser, with an English/Hindi switch and a search tab.

**Live demo:** _add your Streamlit link here after deploying (see "Put it online" below)._

## Architecture

```text
      user (CLI or web page, English/Hindi)        AI assistant (Claude etc.)
                        |                                   |
                        v                                   v
             +---------------------+              +-------------------+
             |  LangGraph agent    |              |    MCP server     |
             |  (agent.py)         |              |  (mcp_server.py)  |
             |                     |              |  find_schemes     |
             |  record_answer      |              |  check_eligibility|
             |       |             |              +---------+---------+
             |     check  -------- | --------+              |
             |    /     \          |         |              |
             |  ask    report      |         v              v
             +---------------------+   +-------------------------+     +------------------+
                        |              |   Rules engine          |     |   Retriever      |
             free text  |              |   (rules.py)            |     |  (retriever.py)  |
             "I am a    v              |   plain Python, no AI   |     |  keyword TF-IDF  |
             60 yr old  extract.py     |   eligible/maybe/not    |     |  | Chroma        |
             farmer"    (regex, or     +------------+------------+     |  | pgvector      |
                        optional LLM)               |                  +--------+---------+
                                                    v                           |
                                          data/schemes.json  <------------------+
                                          (rules + sources)
```

**How one turn works**

1. `record_answer` stores what the user typed. On the first turn it reads a free-text sentence and fills in age, gender, occupation and so on.
2. `check` runs every scheme's rules and picks the **next question that helps decide the most schemes that are still undecided**. A scheme that has already failed one rule needs no more questions.
3. If there is a useful question, `ask` returns it. Otherwise `report` ends the conversation with the results.

## Run it

Needs Python 3.11 or newer.

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m scheme_finder                      # chat in English
python -m scheme_finder --lang hi            # chat in Hindi
python -m scheme_finder --search "pension for street vendors"
python -m scheme_finder --all                # also show schemes you don't qualify for

pytest -v                                    # 80 tests pass with no API key or database
                                             # (1 Chroma test is skipped unless chromadb is installed)
```

### Web page

```bash
streamlit run app.py                         # opens http://localhost:8501
```

### Put it online (free)

1. Push this repo to GitHub.
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with your GitHub account.
3. Click **Create app**, pick this repo, branch `main`, main file `app.py`, then **Deploy**.
4. Paste the link you get into the "Live demo" line at the top of this README.

### MCP server

```bash
python -m scheme_finder.mcp_server           # stdio transport
python examples/mcp_client_demo.py           # starts the server and calls both tools
```

To use it from Claude Desktop, add this to its MCP config (use your own path):

```json
{ "mcpServers": { "scheme-finder": {
    "command": "python", "args": ["-m", "scheme_finder.mcp_server"],
    "cwd": "/path/to/scheme-finder" } } }
```

### Optional extras

```bash
pip install -r requirements-optional.txt

# Both vector backends download a multilingual embedding model on first use (needs internet).

# Vector search with pgvector
docker compose up -d
SCHEME_FINDER_RETRIEVER=pgvector python -m scheme_finder --search "बुढ़ापे की पेंशन"

# Vector search with Chroma (no server, stores data in ./.chroma)
SCHEME_FINDER_RETRIEVER=chroma python -m scheme_finder --search "help to build a house"

# Let Claude read the first free-text sentence (needs `ant auth login` or ANTHROPIC_API_KEY)
SCHEME_FINDER_USE_LLM=1 python -m scheme_finder
```

## Project layout

```text
data/schemes.json          scheme rules, benefits, documents, links, sources
scheme_finder/
  schemes.py               loads the JSON
  profile.py               the questions (en/hi) and answer parsing ("2.5 lakh" -> 250000)
  rules.py                 eligibility engine + "which question next"
  agent.py                 LangGraph graph (with a plain-Python fallback)
  extract.py               free text -> profile (regex; optional Claude)
  retriever.py             keyword / Chroma / pgvector search
  mcp_server.py            MCP tools
  cli.py, i18n.py          chat interface and English/Hindi text
app.py                     Streamlit web page (same agent and rules)
tests/                     80 pytest tests, including 15 sample people
.github/workflows/tests.yml  runs the tests on every push (Python 3.11-3.13)
```

## Design decisions and trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| Eligibility rules in plain Python, not decided by an LLM | Same answer every time, explainable reasons, free, testable without an API key | Every rule change is a manual edit to the JSON |
| Rules stored as data (JSON), not code | Adding a scheme means adding a JSON block; non-programmers can review it | Only simple conditions (`eq`, `in`, `gte`, `lte`, `between`, `is_true`, `is_false`, `any_of`) |
| Three-way result (eligible / maybe / not) | People often don't know an answer; "maybe" plus the missing fact is more honest than guessing | Users can end with several "maybe" results |
| Ask the most useful question next | Fewer questions; a 72-year-old isn't asked about scholarships | Question order changes from person to person |
| LangGraph for the conversation, with a fallback | Clear nodes and edges, easy to add steps (e.g. an LLM step); fallback keeps it runnable anywhere | Small extra dependency for a simple flow |
| Keyword search by default, vectors optional | Tests and CI need no database or model download | Keyword search misses synonyms that vector search catches |
| LLM only for reading free text | It is good at language, but the decision stays deterministic; it falls back to regex on any failure | Without it, the first sentence is understood only roughly |

## Limitations

- Rules are simplified from official pages. Some conditions (land records date, professions in the family, past housing benefits) are shown as "Also check" notes instead of being asked.
- Only central schemes; state schemes are not covered yet.
- Documents and some text are English only.
- The pgvector backend is not covered by automated tests (CI has no database); the Chroma backend has one test that runs when chromadb is installed.

## Ideas for next steps

- Add state schemes, and ask for the state only when a state scheme needs it
- A small web or WhatsApp front end
- A job that checks the official pages for rule changes
