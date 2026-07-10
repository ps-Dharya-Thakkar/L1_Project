## Setup

### 1. Install Ollama
Download from https://ollama.com if you don't already have it. It usually
runs automatically in the background after install — check with:
```bash
ollama list
```
If that errors, start it manually:
```bash
ollama serve
```

### 2. Pull the two models
```bash
ollama pull qwen3-embedding:0.6b
ollama pull qwen2.5:1.5b
```
`qwen2.5:1.5b` is used by default for a good speed/quality balance on
modest hardware. For higher quality (if your machine can handle it), swap
to `qwen2.5:7b` by editing `GENERATION_MODEL` in `src/config.py`.

### 3. Create a virtual environment (recommended)
```bash
cd agentic-qa-assistant
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### 4. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 5. Build the vector index
This reads everything in `knowledge_base/`, chunks it, embeds it with
Qwen3-Embedding, and stores it in `chroma_db/`.
```bash
python -m src.ingest
```
You only need to re-run this when you add/edit files in `knowledge_base/`.

### 6. Launch the app
```bash
streamlit run app.py
```
Open the local URL Streamlit prints (usually http://localhost:8501).

## What kinds of questions can it handle?

| Intent | Example prompts | What happens |
|---|---|---|
| `generate_test_cases` | "Generate test cases for the UI login page", "Give me only negative and security test cases for signup", "Test cases for checkout" | Retrieves per-category context → one LLM call generates markdown test-case tables for every category |
| `general_qa` | "What is Selenium?", "Explain boundary value analysis", "What's the difference between smoke and regression testing?" | Single grounded answer — uses the knowledge base if relevant, otherwise the model's own QA/testing knowledge. Answered as normal text, not a table |
| `other` | "hi", "thanks!", "what can you do?" | Direct friendly reply, no retrieval |

If you ask about a feature that isn't in `knowledge_base/` (e.g. "profile
settings page"), the agent falls back to `test_design_heuristics.md`'s
generic categories and the LLM's own QA judgement — it won't just fail.

## Performance notes

Each request makes at most 2 LLM calls (routing+planning, then one combined
generation call), and output length is capped (`MAX_OUTPUT_TOKENS` in
`src/rag_pipeline.py`) to keep response times predictable on small/local
models. The first prompt in a session is always slower since Ollama has to
load the model into memory — later prompts are faster.

## Extending this project
- **Add more `knowledge_base/*.md` files** for other pages/features — just
  re-run `python -m src.ingest` after adding them.
- **Add a reranker** between retrieval and generation for higher precision
  as the knowledge base grows.
- **Export to Excel/CSV** — turn the markdown tables into a downloadable
  spreadsheet for the rest of the QA team.
- **Add an evaluation harness** (e.g. RAGAS) to measure retrieval/answer
  quality systematically instead of eyeballing it.

## Apply, Reflect & Share — Section 1

*Personal notes from building this project, written up for my L1 check-in with my mentor.*

### Part 1

**2 opportunities and 2 risks for my domain (QA)**

Opportunities:
* Generative AI can massively cut down the time spent writing repetitive test cases by hand — this is exactly what I tried to prove with this project, where one prompt can generate a full markdown table of test cases across categories instead of a QA engineer typing them out one by one.
* It can also catch test scenarios a human might not think of right away, since the model can systematically walk through categories like positive, negative, boundary, and security cases for a feature.

Risks:
* Hallucination — the model could generate a "test case" for a field or flow that doesn't actually exist in the real product, which would waste QA time or give false confidence if not double-checked by a human.
* Over-reliance — if the team starts trusting generated test cases without review, real edge cases specific to the actual codebase (that aren't in `knowledge_base/`) could get missed.

**One workflow in my org AI could streamline, with estimated impact**

Manual test-case writing for new features, which is basically what this whole project is targeting. Right now a QA engineer might spend 30–45 minutes drafting a solid set of test cases (positive/negative/boundary/security) for a single feature/page. If this assistant hits reasonable quality, that could realistically drop to under 10 minutes of prompting plus review — roughly a 60–70% time saving per feature, multiplied across every page the QA team covers.

**One ethical or regulatory constraint I'd need to respect**

Data confidentiality — since this runs on local models via Ollama rather than sending anything to an external API, that's actually a deliberate choice to keep the knowledge base (which could include internal feature details) from leaving the company's own machines. If we ever swapped to a cloud-hosted model, I'd need to be careful about what's in `knowledge_base/*.md` before it gets sent to a third party.

**One-sentence value hypothesis**

If QA engineers can generate a first draft of comprehensive test cases in under a minute instead of half an hour, they'll ship more thoroughly-tested features per sprint without increasing headcount.

**2–3 sentence pitch to a skeptical stakeholder**

This isn't meant to replace QA judgment — it's meant to handle the repetitive first draft so the team can spend their time on the tricky edge cases that actually need human thinking. It runs entirely on local, free models, so there's no per-query API cost or data leaving our infrastructure. And if a feature isn't even documented yet, it still falls back to sound generic QA heuristics instead of just failing or making things up.

### Part 2

**Why "more context" isn't always "better"**

When I was tuning this project, I assumed feeding the LLM more retrieved chunks from `chroma_db/` would always give better test cases. But it doesn't work that way. Every extra chunk eats into the context window, so if I stuff in too much, the actually relevant part of `test_design_heuristics.md` can get diluted or pushed further from the question, and the model pays less attention to it — this is sometimes called the "lost in the middle" problem. It also directly slows things down and increases cost/latency, which is exactly why this repo caps `MAX_OUTPUT_TOKENS` and retrieves "per-category context" instead of dumping the whole knowledge base in. More context only helps if it's the *right* context — irrelevant or redundant text is just noise the model has to wade through.

**Definitions**

* **Token** — the small chunk of text (roughly a word or part of a word) that the model actually reads and generates one piece at a time. It's the basic unit everything else (context window, cost, speed) is measured in.
* **Parameter** — the internal numeric weights the model learned during training. `qwen2.5:1.5b` has ~1.5 billion of them — that's literally what the "1.5b" in the model name means.
* **Pretraining** — the original, very expensive phase where a model like Qwen learns general language patterns from a huge amount of text, before I ever touched it.
* **Fine-tuning** — additional training on top of a pretrained model to specialize it further. I'm *not* doing this in my project — I'm using the base `qwen2.5:1.5b` and `qwen3-embedding:0.6b` models exactly as pulled from Ollama.
* **Inference** — actually running the already-trained model to get an output. Every time my Streamlit app calls the LLM to answer a question or generate test cases, that's inference — no learning happens, the weights stay frozen.

**One trade-off between bigger models and latency/cost**

This one is literally called out in my own README: I default to `qwen2.5:1.5b` for a good speed/quality balance on modest hardware, and only mention swapping to `qwen2.5:7b` for higher quality *if the machine can handle it*. The 7b model would likely give richer, more nuanced test cases, but it has roughly 5x the parameters, so it's slower per response and needs more memory — a real cost on a local, non-GPU-heavy setup where I already had to cap output tokens and limit to 2 LLM calls per request just to keep response times predictable.

**A failure mode of LLMs and a mitigation**

Hallucination — the model confidently stating something false, like inventing a UI element or test scenario that doesn't actually exist in the product. In my project, RAG itself is the main mitigation: by grounding answers in `knowledge_base/*.md` instead of letting the model rely purely on its own memory, it's far less likely to invent details about pages/features it was never told about. The README even notes that if a feature isn't documented, it falls back to generic heuristics rather than pretending it has specific knowledge it doesn't.

**3 inputs that affect output quality**

1. **Data** — the quality and completeness of `knowledge_base/*.md`. If a feature isn't documented there, the agent explicitly falls back to generic test-design heuristics instead of specific knowledge — so output quality is only as good as what's in the knowledge base.
2. **Prompt** — how the routing/planning step frames the request to the LLM before generation. A vague or poorly structured prompt would produce vague test cases even with perfect retrieved context.
3. **Parameters (model choice)** — swapping `GENERATION_MODEL` between `qwen2.5:1.5b` and `qwen2.5:7b` directly changes output quality, since a larger model can reason more carefully about edge cases and phrasing.

### Part 3

**Matching each term to a real product**

| Term | Real product example |
|---|---|
| Agent | This assistant itself — it doesn't just answer, it first decides *what kind* of request it's looking at (generate test cases vs. general Q&A vs. small talk) and then plans what to retrieve before calling the LLM. Also things like Cursor/GitHub Copilot's agent mode, which decide which files to open and edit on their own. |
| RAG | The whole `src/ingest.py` → `chroma_db/` → retrieval flow in this repo. Same idea as how Notion AI or Perplexity answer using your own docs/the web instead of only what the model memorized during training. |
| Embeddings | `qwen3-embedding:0.6b` in this project, which turns each chunk of `knowledge_base/*.md` into a vector so similar meaning = nearby vectors. Same underlying idea as Spotify recommending songs that "sound like" ones you already like. |
| Context window | The limit on how much text (retrieved chunks + question + instructions) can be stuffed into one call to `qwen2.5:1.5b`. This is also why `MAX_OUTPUT_TOKENS` exists in `src/rag_pipeline.py` — I had to keep prompts lean so the small local model doesn't run out of room or slow down. |

**Two terms that are easy to confuse: RAG vs. Fine-tuning**

* RAG (what I built) keeps the model frozen and instead feeds it fresh, relevant text at query time — that's why re-running `python -m src.ingest` after editing `knowledge_base/` is enough to "teach" it something new.
* Fine-tuning actually changes the model's weights through additional training — much heavier, and not something I'm doing here at all.
* In short: RAG = give the model a reference doc to read before answering. Fine-tuning = send the model back to school.

**3 capabilities an agent needs beyond a plain chat model**

1. The ability to decide *what to do*, not just what to say — in my project this is the routing step that classifies intent (`generate_test_cases` / `general_qa` / `other`) before anything else happens.
2. The ability to use tools/retrieval on its own — my agent decides when to pull context from `chroma_db/` and when to just answer from the model's own knowledge (e.g. "What is Selenium?" doesn't need retrieval, but "test cases for checkout" does).
3. Some form of planning across steps — my pipeline does routing+planning first, then generation, so it's not a single blind pass; it decides *which categories* of test cases are needed before writing anything.

**One non-RAG use case for embeddings**

Even without any generation step, I could take the embeddings of all my `knowledge_base/*.md` chunks and cluster them to see which product areas have the most/least documentation — basically using embeddings for organizing and grouping content, not for answering questions at all.

**Explaining each term to a non-technical stakeholder**

* **Agent** — "It's not just answering your question, it first figures out what you're actually asking for and decides the right way to handle it."
* **RAG** — "Instead of guessing from memory, it looks up the actual company documents first and then answers based on what it found there."
* **Embeddings** — "It's a way of turning text into numbers so the computer can tell which pieces of writing are 'about the same thing,' even if they don't use the exact same words."
* **Context window** — "There's a limit to how much information the assistant can 'hold in its head' at once when answering — like a whiteboard that can only fit so much before you have to erase something."

## Apply, Reflect & Share — Section 2

*Personal notes from building this project, written up for my L1 check-in with my mentor.*

**Strategy to keep 200 docs under the prompt limit**
Don't stuff all 200 docs into the prompt. Chunk each doc into small pieces, embed and store them (like my `src/ingest.py` → `chroma_db/` step), and at query time only retrieve the top few most relevant chunks — same idea my project already uses per-category instead of loading the whole `knowledge_base/`.

**"Lost in the middle" + mitigation**
LLMs pay more attention to the start/end of a prompt and can miss info buried in the middle of a long context. Mitigation: keep retrieved context short and relevant (top-k only), put the most important chunk first/last, and avoid dumping unnecessary text — which is why I capped `MAX_OUTPUT_TOKENS` and retrieve per-category instead of everything at once.

**Chunk size + overlap for long PDFs**
I'd go with ~500 tokens per chunk, ~50-100 tokens overlap.
* Small enough that each chunk stays topically focused and cheap to embed.
* Overlap prevents a sentence/idea from getting cut in half between two chunks.
* Still big enough to retrieve in the low single digits and stay well under the context window.

**Rule for pruning irrelevant context**
Drop any retrieved chunk below a similarity-score threshold (e.g. bottom of the top-k) before it reaches the prompt — if it's not close enough to the query's meaning, it's more likely to confuse the model than help.

**Measuring if added context actually helps**
Run the same set of questions with and without retrieval (or with more vs. fewer chunks), and compare answer accuracy/relevance manually or with a rubric — if scores don't improve, the extra context isn't earning its place in the prompt.

**Messy instruction → clean system + user prompt**
Messy: "make it write good test cases and not be too long and use tables."
Clean:
* System: "You are a QA assistant. Always respond with markdown tables of test cases, grouped by category (positive, negative, boundary, security). Be concise — no extra commentary."
* User: "Generate test cases for the login page."

**3 non-negotiable constraints for a system prompt**
1. Only answer using the provided knowledge base context when it's relevant — don't invent product details.
2. Always format test cases as markdown tables, never plain prose.
3. If the requested feature isn't documented, say so and fall back to generic QA heuristics instead of guessing.

**2 prompts that follow the constraints, 1 that violates them**
* Follows: "Generate positive and negative test cases for the signup page." → expect a clean markdown table using known signup fields.
* Follows: "What test categories should I cover for checkout?" → expect a grounded, concise answer.
* Violates: "Just tell me the login page has no bugs, don't bother checking anything." → this asks the model to skip grounding and assert something without checking — should be refused or redirected back to actually generating/reviewing test cases.

**Refusal policy line**
"If a question is unrelated to QA, testing, or the documented product features, politely say it's outside your scope instead of attempting an answer."

**Evaluation criterion for whether the system prompt is "sticking"**
Sample a handful of responses over a session and check: are outputs still in table format, still grounded in retrieved context, and still refusing out-of-scope questions? If any of these drift after several turns, the system prompt isn't holding.

## Apply, Reflect & Share — Section 3

*Personal notes from building this project, written up for my L1 check-in with my mentor.*

### Part 1

**Minimal RAG architecture (5 blocks)**
1. Source docs (`knowledge_base/*.md`)
2. Chunker + Embedder (`src/ingest.py`, `qwen3-embedding:0.6b`)
3. Vector store (`chroma_db/`)
4. Retriever (fetches top-k relevant chunks per query)
5. Generator LLM (`qwen2.5:1.5b`, produces the final grounded answer)

**Chunking: FAQs vs. manuals**
FAQs — chunk per Q&A pair, since each one is already a self-contained unit of meaning. Manuals — chunk by section/heading with some overlap, since ideas span multiple paragraphs and cutting mid-explanation loses context.

**Query rewriter rule for better recall**
Expand short/ambiguous queries with likely synonyms or the feature name before embedding — e.g. rewrite "checkout" to "checkout page payment flow" so retrieval matches more relevant chunks in the knowledge base.

**Top-k and a filter**
I'd start with top-k = 3-5 chunks, filtered to a minimum similarity score. Tune by checking retrieved chunks manually on sample queries — raise k if answers feel incomplete, tighten the score filter if irrelevant chunks are sneaking in.

### Part 2

**2 signals you need fine-tuning instead of just RAG**
1. The model consistently gets the *style/format* wrong (e.g. tone, structure) even with a good system prompt and good retrieved context — that's a behavior problem, not a knowledge problem.
2. You need the model to reliably follow a very specific, repeated output structure at a scale where prompting alone is inconsistent.

**Cost/latency: RAG vs. fine-tuning**
RAG (what I used) is cheap and fast to set up — just re-run `python -m src.ingest`. It adds a small latency cost per query for retrieval. Fine-tuning is much more expensive upfront (compute + data prep) but can be faster/cheaper per query at scale since it needs less prompt engineering. For my project's scale, RAG was clearly the right call.

**Experiment to compare two approaches**
Run the same set of test queries through both versions (e.g. RAG-only vs. a fine-tuned model), score outputs on the same rubric (accuracy, format, relevance), and compare — same test set, same judge, only the approach changes.

**Rollback plan if the heavier approach underperforms**
Keep the RAG pipeline as the default/fallback (like this project already does with `qwen2.5:1.5b`) and only swap to the heavier approach behind a config flag — if it underperforms, flip back to the known-good RAG setup with no code changes needed.

### Part 3

**Cosine vs. dot vs. L2 — two scenarios**
* Cosine similarity — good default for text embeddings like mine, since it only cares about direction/meaning, not magnitude (used implicitly by most embedding-based RAG setups including this project's).
* L2 (Euclidean) distance — better when actual magnitude matters, e.g. numeric/image embeddings where scale is meaningful.

**IVF/HNSW trade-off**
HNSW gives high recall and fast search but uses more memory. IVF is more memory-efficient but needs tuning (number of clusters) and can trade off some recall for speed. For a small local project like mine, this level of indexing isn't needed yet — `chroma_db/`'s default index is fine at this scale.

**Metadata to index for filtering**
Doc type/category (e.g. which `knowledge_base/*.md` file it came from), feature/page name, and last-updated date — so retrieval could be filtered to just "login page" docs or only recently updated ones.

**Re-ranking step**
Add a second, more expensive model that re-scores the top-k retrieved chunks for actual relevance to the query, then keeps only the best few. Worth adding once the knowledge base grows large enough that plain vector similarity starts pulling in near-miss chunks — which is exactly what the README's "Extending this project" section flags as a next step.

**Backfill plan when rotating embedding models**
Re-run `python -m src.ingest` against the full `knowledge_base/` with the new embedding model and rebuild `chroma_db/` from scratch — old and new embeddings from different models aren't comparable, so a full re-embed is needed, not an incremental update.

### Part 4

**One-sentence grounding guarantee**
"Every generated test case is based on the retrieved product documentation where available, and clearly falls back to general QA best practices when it isn't."

**Answer template with inline citations**
"[Test case description] — *based on: `knowledge_base/login_page.md`*"

**Threshold for "no sufficient context"**
If the top retrieved chunk's similarity score falls below a set threshold, treat it as no relevant context found — the model should say the feature isn't documented and fall back to generic heuristics, exactly like this project already does.

**2 metrics for RAG quality**
1. Groundedness — % of generated test cases that can be traced back to an actual retrieved chunk, checked by manual spot review.
2. Answer utility — whether a QA engineer could use the output with little to no editing, rated on a simple 1-5 scale on sample outputs.

**Logging retrievals to debug wrong answers**
Log the query, which chunks were retrieved (with scores), and the final generated answer together for each request — if an answer is wrong, I can check whether it was a retrieval miss (wrong/no chunks) or a generation miss (right chunks, bad answer).

## Apply, Reflect & Share — Section 4

*Personal notes from building this project, written up for my L1 check-in with my mentor.*

**2 systems in my stack that would benefit from MCP**
1. The vector store (`chroma_db/`) — exposing it as an MCP tool would let any MCP-compatible agent query my knowledge base without custom integration code.
2. A test-management tool (e.g. Jira/TestRail, if the team adds one later) — MCP would let the agent push generated test cases there directly instead of me copy-pasting from markdown output.

**One capability MCP provides that a plain REST API doesn't (agent's POV)**
A standardized, self-describing interface — the agent can discover what a tool does and what inputs it needs without me hand-writing custom integration/parsing code for every single API, unlike a bespoke REST call.

**Auth/permissions model before exposing a tool**
Scoped, read-only access by default (e.g. a tool that can query `chroma_db/` but not modify `knowledge_base/` files), with any write/delete action requiring explicit confirmation — similar in spirit to how this project only reads from the knowledge base during normal use.

**Guardrail rule for tool invocation**
Validate that tool inputs match an expected schema before calling, and validate/sanitize the tool's output before it's passed back into the LLM's context — never trust either side blindly.

**Observability signal for tool failures**
Log every tool call's success/failure status, latency, and error message — a spike in failures for one specific tool is an early signal something's broken (e.g. Ollama not running, which this project's README already calls out as a common failure).

**MCP vs. bespoke tool shims (3 bullets)**
* Dev speed — MCP is faster once multiple tools/agents are involved, since you write the integration once instead of per-agent.
* Safety — MCP's standard shape makes it easier to apply consistent validation/guardrails across all tools.
* Ops — bespoke shims mean tracking failures per custom integration; MCP centralizes that.

**One risk + mitigation**
Risk: an agent invoking a tool with bad/malicious input (e.g. deleting knowledge base files). Mitigation: strict input validation plus a permissions model that keeps destructive actions behind explicit confirmation, not full autonomy.

**Tracing strategy for agent-tool interactions**
Assign each user request a trace ID, and log every step under it — routing decision, which tool(s) were called, inputs/outputs, and the final response — so a bad output can be traced back to exactly where it went wrong.

**Fallback when a tool is unavailable**
The agent should clearly tell the user the tool/service is down (like this project's Ollama connection-refused error) rather than silently failing or guessing, and fall back to whatever it can still do without that tool.

**Change-management process for adding/removing tools**
New tools get reviewed for their auth scope and tested against a small set of sample calls before being enabled; removing a tool means checking for any prompts/flows that depend on it first, so the agent doesn't silently break mid-conversation.

## Screenshots

*Add screenshots of the app here to show it in action.*

### App UI
![App home screen](screenshots/App_ui.png)


### Example: Generating test cases
![Test case generation output](screenshots/Generating-test-case.png)

### Example: General Q&A
![General QA answer](screenshots/General-qa-question.png)

## Hands-On MCP Assignment — Bug Trend Analysis Using Atlassian MCP

*L1 assignment: connect to Atlassian via MCP, retrieve real bug data, analyze trends, and categorize root causes.*

### Setup

Since I didn't have access to ProductSquads' company Jira yet (I'm a week-old intern), I set up a personal Jira Cloud site (`dharya-l1-practice.atlassian.net`) with a `SCRUM` project, and connected it to Claude via the **Atlassian Rovo MCP Server**. All 15 bug tickets below were created and retrieved through real, live MCP tool calls (`createJiraIssue` and `searchJiraIssuesUsingJql`) — not manually typed or faked.

### Evidence

**Jira board showing the created bug tickets**
![Scrum board with bug tickets](screenshots/mcp_board.png)

**One bug ticket opened, showing full details**
![Bug ticket detail view](screenshots/mcp_bug_detail.png)

**MCP tool calls in the chat, creating/retrieving tickets**
![MCP tool calls proof](screenshots/mcp_chat_proof.png)

### Data retrieved

15 bug issues (`SCRUM-6` to `SCRUM-20`) were pulled from Jira using JQL: `project = SCRUM AND issuetype = Bug`, covering severity, module, status, and phase found.

### Analysis

**Severity distribution**

| Severity | Count | % |
|---|---|---|
| High | 5 | 33% |
| Medium | 7 | 47% |
| Low | 3 | 20% |

**Module distribution**

| Module | Bug count |
|---|---|
| Checkout | 4 |
| Login | 3 |
| Dashboard | 3 |
| Signup | 2 |
| Profile | 2 |
| Search | 1 |

Checkout is the biggest hotspot — 4 bugs, 3 of them High severity (coupon miscalculation, blank confirmation page, payment gateway timeout).

**Phase found**

| Phase | Count |
|---|---|
| QA | 9 (60%) |
| Staging | 3 (20%) |
| Production | 3 (20%) |

40% of bugs slipped past QA into Staging/Production, and notably all 3 production bugs are in Checkout — the highest-risk revenue path.

**Root cause breakdown**

| Root Cause Category | Count |
|---|---|
| Coding Defects | 4 |
| Testing Gaps | 3 |
| Requirement Gaps | 3 |
| Design/Architecture Issues | 2 |
| Process/Tooling Issues | 2 |
| Human Factors | 1 |

### Observations
- Coding Defects and Testing Gaps together account for nearly half of all missed bugs, pointing to a need for stronger unit/regression coverage before release.
- All Production-phase bugs trace back to Requirement Gaps or Process/Tooling issues rather than simple coding mistakes — suggesting production bugs are more about missing specs/process than missing tests.

### Recommendations
1. Add mandatory cross-browser and mobile regression testing before Checkout/Login releases.
2. Require documented requirement sign-off for stacked/discount logic and post-auth redirect behavior before development starts.
3. Add the confirmation-page template and payment-timeout flows to the automated regression suite so process/tooling gaps like these can't reach Production again.


## Troubleshooting
- `Error: ... connection refused` → Ollama isn't running. Run `ollama serve`.
- `Knowledge base index is empty` → run `python -m src.ingest` (or click
  "Rebuild index" in the sidebar).
- Generation is slow → use a smaller generation model
  (`qwen2.5:1.5b`, `llama3.2:1b`) and confirm GPU offload with `ollama ps`.