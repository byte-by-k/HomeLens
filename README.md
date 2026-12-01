# Home Lens

**Understand whether a house truly fits your family—not just your search filters.**

Home Lens is a Streamlit project that looks up one US property by
address and compares it with a buyer's stated preferences. It returns a structured,
explainable recommendation rather than a free-form chatbot answer.

## Why HomeLens when property search platforms already exist?

I wanted to move beyond listing filters and explore how a buyer can evaluate a property against specific needs, costs and available evidence.

| Alternative | Where it fits | What HomeLens explores |
| --- | --- | --- |
| Zillow / Redfin | Searching listings, comparing properties and market information | Evaluating one property against an explicit buyer profile and explaining trade-offs. |
| Mortgage calculators | Straightforward affordability and monthly payment calculations | Combining deterministic cost estimates with preferences, risks and missing information. |
| General-purpose AI chat | Flexible questions and discussion | Structured fit recommendations, editable property facts, document citations and confidence-gated Q&A. |

**When I'd use it:** as a personal decision-support experiment after finding a candidate property. I'd still use listing platforms for discovery and professionals for inspection, legal and financial advice. The score is not an appraisal, property facts need verification, and missing evidence should remain explicit. HomeLens uses RentCast rather than scraping listing sites.

---

## Problem statement

Property listings expose facts but do not explain how those facts relate to a
specific family's budget, commute, space, maintenance tolerance, and must-have
features. This application organizes those tradeoffs while keeping unknown facts
visible.

## API-enhanced scope

> Property information is manually entered in the Week 1 MVP so the project can focus on LangChain, prompt engineering, structured output, and explainable AI recommendations. Automatic listing-data retrieval is intentionally deferred to a future iteration.

The project now includes the originally deferred API enhancement because it greatly
reduces manual entry. RentCast retrieves public property records and any matching
sale listing from a full US address. Returned values remain editable and must be
reviewed. The optional listing URL is still reference text only and is never opened
or scraped. The Week 2 extension adds document-grounded RAG with Pinecone and a
small LangGraph workflow; it still has no Zillow integration or web scraping.

## Features

- Buyer-preference and property-information forms
- RentCast address lookup that prefills available property details
- Deterministic mortgage, ownership-cost, and upfront-cash estimate
- Fictional sample property for demonstrations
- Input validation before any model request
- A 0–100 fit score and one of three recommendations
- Matching features, unmet needs, risks, and missing facts
- Exactly five questions for the listing agent
- Explicit assumptions and responsible-AI disclaimer
- Session-state preservation across Streamlit reruns
- Friendly handling of missing credentials and common OpenAI errors
- Multiple-PDF ingestion with filename and page metadata
- Pinecone retrieval, confidence gating, grounded answers, and citations
- Safe refusal when uploaded documents do not support an answer

## Application workflow

```text
Property address → RentCast API → Editable property form
                                  +
Buyer preferences                 
        +
Reviewed property information
        ↓
LangChain ChatPromptTemplate
        ↓
ChatOpenAI
        ↓
Pydantic structured output
        ↓
Streamlit recommendation
```

## Architecture

```text
app.py                 Streamlit form and result presentation
property_lookup.py     RentCast lookup and response normalization
mortgage_calculator.py Standard amortization and itemized cost calculations
validation.py          Deterministic input validation
home_analysis_chain.py Prompt, ChatOpenAI configuration, and LCEL chain
prompts/                External system and human prompt templates
models.py              Pydantic output contract
tests/                 Unit tests with no live model requests
rag/                   Ingestion, Pinecone retrieval, and LangGraph workflow
ui/                    Property Knowledge Assistant presentation module
evaluation/            Question set and deterministic evaluation runner
```

The UI assembles plain Python dictionaries. Validation rejects incomplete or
invalid values before `home_analysis_chain.py` sends them to the model. The model
response must pass the `HomeAnalysis` Pydantic schema before it reaches the UI.

## LangChain implementation

`home_analysis_chain.py` uses supported package-level imports:

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
```

`ChatOpenAI` is configured with a low temperature, a 45-second timeout, and two
retries. `with_structured_output(HomeAnalysis)` asks the model provider to return
the required schema. The application never manually parses a free-form answer.

## ChatPromptTemplate

The prompt text lives in `prompts/system_prompt.txt` and
`prompts/human_prompt.txt`. The chain loads these files relative to its own source
location, so it works locally and after deployment. The prompt has two separate
messages:

- The **system message** establishes the impartial role, evidence boundaries,
  relevant decision criteria, and responsible-AI restrictions.
- The **human message** supplies clearly labeled `BUYER PROFILE`,
  `PROPERTY INFORMATION`, `KNOWN CONCERNS`, and `ANALYSIS REQUEST` sections.

The form data is serialized into readable JSON within the human message. That
makes each supplied fact explicit and keeps the prompt easy to explain.

## LangChain Expression Language

LangChain Expression Language (LCEL) connects compatible components using `|`:

```python
structured_llm = llm.with_structured_output(HomeAnalysis)
analysis_chain = prompt | structured_llm
```

The formatted prompt flows into the structured model, and the chain returns a
validated `HomeAnalysis` instance.

## Pydantic structured output

`HomeAnalysis` is the response contract. Pydantic enforces:

- A fit score from 0 through 100
- `Strong Fit`, `Consider`, or `Not Recommended`
- Exactly five listing-agent questions
- Named lists for fits, unmet preferences, risks, missing information, and assumptions
- A final explanation and disclaimer

If the model cannot satisfy this contract, the UI reports a structured-output
error instead of showing unreliable partial data.

## Mortgage and ownership-cost estimate

The mortgage calculator is deterministic and does not use an LLM. It applies the
standard fixed-rate amortization formula and itemizes principal and interest,
property tax, homeowners insurance, HOA, PMI when the down payment is below 20%,
and an optional maintenance reserve. It also estimates closing costs and cash
needed before closing. All rates and costs are editable assumptions, not quotes.

## Prompt-engineering approach

The prompt uses five core techniques:

1. **Role** — an impartial research assistant, not a salesperson.
2. **Evidence boundary** — only user-supplied facts may be used.
3. **Decision criteria** — price, space, age, recurring costs, schools, commute,
   maintenance, and must-have features are named explicitly.
4. **Uncertainty handling** — unknowns and assumptions receive separate fields.
5. **Safety boundaries** — no protected-characteristic inference, demographic
   assumptions, appreciation guarantees, or professional-advice claims.

## Technology stack

- Python 3.11+
- Streamlit
- LangChain and LangChain Core
- LangChain OpenAI integration
- OpenAI Python SDK
- Pydantic
- python-dotenv
- pytest
- uv for dependency management and reproducible environments

## Local setup with uv

Prerequisite: install [uv](https://docs.astral.sh/uv/getting-started/installation/).
The repository selects Python 3.12 through `.python-version`; uv can download that
version automatically when it is not already installed.

```bash
cd /path/to/HomeLens
uv sync --locked
cp .env.example .env
```

`uv sync --locked` creates and manages `.venv` from `pyproject.toml` and
`uv.lock`. Activating the virtual environment or running `pip install` is not
required.

Edit `.env` and add your own OpenAI API key and model:

```text
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4.1-mini
RENTCAST_API_KEY=your_rentcast_api_key_here
```

Never commit `.env`. It is already excluded by `.gitignore`.

## Replit setup

1. Create a new **Python** Repl.
2. Upload all project files, including `pyproject.toml`, `uv.lock`,
   `.python-version`, and the `tests` folder.
3. In Replit **Shell**, install uv if the `uv` command is unavailable:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

4. Install the locked project environment:

   ```bash
   uv sync --locked
   ```

5. Open **Tools → Secrets** and create:

   - `OPENAI_API_KEY` with your API key
   - `OPENAI_MODEL` with `gpt-4.1-mini` or another model that supports structured output
   - `RENTCAST_API_KEY` with your RentCast API key

6. Set the Replit Run command to:

   ```bash
   uv run --locked streamlit run app.py --server.address 0.0.0.0 --server.port 3000
   ```

7. Select **Run** and open the web preview.

Do not upload a local `.env` file to Replit or paste a key into source code.

## Environment variables

| Variable | Required | Purpose |
|---|---:|---|
| `OPENAI_API_KEY` | Yes | Authenticates model requests |
| `OPENAI_MODEL` | No | Model name; defaults to `gpt-4.1-mini` |
| `RENTCAST_API_KEY` | Yes for lookup | Retrieves property and sale-listing data by address |
| `LLM_MODEL` | No | RAG answer model; defaults to `gpt-4.1-mini` |
| `EMBEDDING_MODEL` | No | Defaults to `text-embedding-3-small` |
| `OPENAI_BASE_URL` | No | Optional OpenAI-compatible provider URL |
| `PINECONE_API_KEY` | Yes for RAG | Authenticates Pinecone requests |
| `PINECONE_INDEX_NAME` | Yes for RAG | Existing Pinecone index name |
| `PINECONE_INDEX_DIMENSION` | No | Must match the index; default `1536` |
| `PINECONE_NAMESPACE_PREFIX` | No | Prefix for property namespaces |
| `RAG_CHUNK_SIZE` | No | Token-equivalent chunk size; default `850` |
| `RAG_CHUNK_OVERLAP` | No | Chunk overlap; default `125` |
| `RAG_TOP_K` | No | Retrieved chunks per question; default `5` |
| `RAG_CONFIDENCE_THRESHOLD` | No | Minimum best similarity; default `0.55` |

The selected model must support structured output through `ChatOpenAI`.

## Run the application

```bash
uv run --locked streamlit run app.py
```

Then open the local URL printed by Streamlit, normally
`http://localhost:8501`.

Run automated checks with:

```bash
uv run --locked pytest
uv run --locked python -m compileall app.py home_analysis_chain.py models.py validation.py rag ui evaluation tests
```

## Sample demonstration

1. Enter a full US address and select **Look Up Property**, or select
   **Load Sample Property** for a credential-free form demonstration.
2. Review and correct the populated fields. Add any values the API could not
   provide, especially school rating, commute, known concerns, and buyer preferences.
3. Point out the fictional-sample notice and manual-entry MVP notice.
4. Select **Analyze Property**.
5. Explain how validation runs before the model.
6. Walk through the recommendation, score, supporting evidence, unknowns,
   questions, assumptions, mortgage breakdown, final assessment, and disclaimers.

The sample represents no real or currently available property. A successful live
analysis requires a valid OpenAI key, API access, and model access.

## Responsible-AI considerations

- The model may use only information the user supplied.
- Missing facts must remain missing rather than being inferred.
- Assumptions are visibly separated from facts.
- The prompt prohibits conclusions based on protected characteristics and
  neighborhood-demographic inference.
- The application provides no guarantees about appreciation, returns, safety,
  school outcomes, or future conditions.
- The result is informational—not financial, legal, appraisal, inspection,
  mortgage, or real-estate advice.
- Buyers should independently verify listing claims and consult qualified
  professionals before making a decision.

## Current limitations

- API information may be incomplete, delayed, or inaccurate and is not independently verified.
- A lookup uses two RentCast requests: one property record and one sale listing.
- Some fields, including school rating, commute, and known concerns, still require review or entry.
- Only one property is analyzed at a time.
- The score is an AI judgment, not an appraisal or deterministic financial model.
- Model output may vary between requests despite the low temperature.
- Uploaded PDFs are analyzed only in the separate Property Knowledge Assistant;
  images, comparable sales, and unprovided live data are not analyzed.
- A valid OpenAI credential and network connection are required for analysis.
- Mortgage results are educational estimates and exclude lender-specific fees,
  utilities, and costs not entered by the user.

## Future roadmap

- **Week 1:** Analyze one manually entered property using LangChain
- **Week 2:** Add property documents, Pinecone retrieval, citations, and safe refusal
- **Week 3:** Improve retrieval with OCR, reranking, and richer document support
- **Week 4:** Add specialized agents and compare two or three properties
- **Week 5:** Add evaluations, scoring consistency, and guardrails
- **Week 6:** Polish the application and prepare the final presentation

Future features should preserve the Week 1 evidence, uncertainty, privacy, and
responsible-AI boundaries.

## Week 2 — HomeLens Property Knowledge Assistant

### Problem statement

Home-buying facts are scattered across inspection reports, seller disclosures,
HOA rules, listing packets, and tax assessments. This assistant searches uploaded
PDFs conversationally while tying each answer to document evidence.

### Architecture and RAG workflow

```mermaid
flowchart LR
    A["Property PDFs"] --> B["PDF loader"]
    B --> C["Cleaning"]
    C --> D["Recursive chunking"]
    D --> E["OpenAI embeddings"]
    E --> F[("Pinecone")]
    Q["User question"] --> G["Dense retriever"]
    F --> G
    G --> H{"Enough evidence?"}
    H -->|Yes| I["Generate grounded answer"]
    H -->|No| J["Safe refusal"]
    I --> K["Answer and citations"]
    J --> K
```

Each non-empty PDF page becomes a LangChain `Document` with `source`, one-based
`page`, and inferred `document_type` metadata. Token-aware recursive chunking keeps
pages separate, and every chunk receives a deterministic `chunk_id`. OpenAI
embeddings are stored in a property-specific Pinecone namespace.

LangGraph makes the runtime path visible and easy to demonstrate:

```text
START → plan_retrieval → retrieve_documents → evaluate_retrieval
      → sufficient: generate_answer → END
      → insufficient: generate_refusal → END
```

`plan_retrieval` uses Pydantic structured output to turn the user's intent into
one or more focused semantic-search queries. It preserves the property reference
and decomposes multi-part questions without relying on hardcoded topic keywords.
The original user question is always retained as a fallback query.

Only sufficiently similar evidence reaches answer generation. The external
generation prompt forbids general knowledge and returns supporting evidence labels
through a second Pydantic model. HomeLens constructs citations from the matching
retrieved metadata—not model-generated filenames. Low confidence or missing valid
evidence produces the required safe refusal.

### Technologies used

- LangChain prompts, OpenAI models, recursive splitter, and Pinecone integration
- LangGraph for explicit retrieval/evidence/generation routing
- Pinecone serverless as the vector database
- `pypdf` for extraction and `tiktoken` for token-aware chunking
- Streamlit for uploads, ingestion status, chat, citations, and evidence display

### Pinecone and local setup

Create a dense serverless Pinecone index named `homelens-property-documents` using
the `cosine` metric and `1536` dimensions for `text-embedding-3-small`. Add these
values to the local `.env` file:

```text
OPENAI_API_KEY=your_openai_key
LLM_MODEL=gpt-4.1-mini
EMBEDDING_MODEL=text-embedding-3-small
PINECONE_API_KEY=your_pinecone_key
PINECONE_INDEX_NAME=homelens-property-documents
PINECONE_INDEX_DIMENSION=1536
```

Never commit `.env`. Then run:

```bash
uv sync --locked
uv run --locked streamlit run app.py
```

Choose **Property Knowledge Assistant** in the sidebar, enter a property reference,
upload one or more PDFs, select **Ingest Documents**, and ask a question. On Replit,
put the same values in **Tools → Secrets** and keep the existing Streamlit Run
command. Pinecone means no local vector-database disk is needed.

### Example questions

- How old is the roof?
- Were any electrical issues identified?
- What repairs were recommended?
- What are the HOA restrictions?
- Is there evidence of water damage?
- What information is available about property taxes?

### Evaluation approach

`evaluation/questions.json` contains 15 direct, multi-document, ambiguous, and
unanswerable questions. After ingesting a representative document set, run:

```bash
uv run python -m evaluation.evaluator --namespace YOUR_NAMESPACE
```

The ignored `evaluation/results.json` report records the answer, retrieved
documents, citations, refusal correctness, retrieval result, and latency. Summary
metrics include citation rate, refusal accuracy, retrieval success rate, and
average latency. This deliberately avoids an opaque LLM-as-a-judge in Week 2.

### Responsible AI, limitations, and future improvements

- Answers are informational and do not replace an inspector, attorney, appraiser,
  lender, or real-estate professional.
- Uploaded text is sent to the configured embedding/model provider and stored in
  Pinecone. Upload only documents the user is authorized to process.
- Text PDFs are supported; scanned/image-only PDFs require future OCR.
- Similarity thresholds are heuristic and need tuning with representative data.
- Reranking, hybrid search, semantic chunking, OCR, and UI deletion controls are
  intentionally deferred.
