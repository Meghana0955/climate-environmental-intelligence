# 🌍 Climate & Environmental Intelligence

A Retrieval-Augmented Generation (RAG) assistant for environmental science.
It answers questions grounded in a curated knowledge base, and can enrich
those answers with **live** weather and air-quality data for any city in
the world — no API key required for the live-data side.

---

## ✨ Features

- **Grounded Q&A chat** — ask questions like *"What causes climate
  change?"* or *"How dangerous is PM2.5?"* and get answers sourced from a
  curated knowledge base, with citations back to the source document and a
  similarity score for each retrieved chunk.
- **Live environmental dashboard** — search any city and see current
  temperature, humidity, wind, and air-quality readings (PM2.5, PM10, O₃,
  NO₂), plus 24-hour trend charts.
- **Live-grounded answers** — optionally blend real-time weather/AQ data
  for a chosen city directly into the assistant's answers, clearly
  distinguished from knowledge-base facts.
- **Runs fully offline for retrieval** — embeddings and vector search run
  locally (no API key, no cost); only answer *generation* calls an LLM.
- **Graceful degradation** — without an LLM key, retrieval still works and
  the app explains how to enable AI answers instead of failing.

## 🧠 How It Works

```
User question
     │
     ▼
Embed query (all-MiniLM-L6-v2, local)
     │
     ▼
FAISS similarity search over knowledge-base chunks
     │
     ▼
Top-k chunks  ──────────────►  formatted context
     │                              │
     ▼                              ▼
(optional) live weather/AQ    Gemini LLM  ──► grounded answer + sources
   for selected city  ────────────►│
```

1. **Ingest** — `.txt` knowledge files in [`data/`](data/) are loaded
   ([`document_loader.py`](src/document_loader.py)) and split into
   overlapping chunks ([`text_splitter.py`](src/text_splitter.py)).
2. **Embed & index** — chunks are embedded locally with
   `sentence-transformers/all-MiniLM-L6-v2`
   ([`embeddings.py`](src/embeddings.py)) and indexed in a FAISS
   `IndexFlatIP` store ([`vector_store.py`](src/vector_store.py)), cached
   to disk in `vector_store/`.
3. **Retrieve** — a user question is embedded and matched against the
   index to pull the most relevant chunks
   ([`retriever.py`](src/retriever.py)).
4. **Augment (optional)** — if a location is set, current weather
   ([`weather_api.py`](src/weather_api.py)) and air-quality
   ([`air_quality_api.py`](src/air_quality_api.py)) data for that city is
   fetched from Open-Meteo and formatted as live context
   ([`data_processor.py`](src/data_processor.py)).
5. **Generate** — the retrieved context, optional live data, and the
   question are assembled into a grounded prompt and sent to Google
   Gemini ([`llm.py`](src/llm.py)), which is instructed to answer only
   from the supplied context and say so explicitly when it can't.
6. **Present** — [`app.py`](app.py) (Streamlit) renders the chat, source
   citations, and a live dashboard with Plotly charts.

## 🗂️ Knowledge Base

Seven curated topic files in [`data/`](data/):

| File | Topic |
|---|---|
| `climate_change.txt` | Climate Change |
| `greenhouse_gases.txt` | Greenhouse Gases |
| `air_quality.txt` | Air Quality |
| `pollution.txt` | PM2.5 & PM10 — Particulate Matter |
| `extreme_weather.txt` | Extreme Weather Events |
| `environmental_health.txt` | Environmental Health |
| `sustainability.txt` | Sustainability & Environmental Protection |

Add more `.txt` files to `data/` and rerun `build_index.py` to extend the
knowledge base.

## 🛠️ Tech Stack

| Layer | Tool |
|---|---|
| UI | [Streamlit](https://streamlit.io) + [Plotly](https://plotly.com/python/) |
| Embeddings | [sentence-transformers](https://www.sbert.net/) (`all-MiniLM-L6-v2`, local, free) |
| Vector search | [FAISS](https://github.com/facebookresearch/faiss) (`IndexFlatIP` / cosine similarity) |
| LLM | [Google Gemini](https://ai.google.dev/) via `google-genai` |
| Live weather & air quality | [Open-Meteo](https://open-meteo.com/) (free, keyless) |
| Geocoding | Open-Meteo Geocoding API (free, keyless) |

## 📁 Project Structure

```
climate-environmental-intelligence/
├── app.py                  # Streamlit app (chat + live dashboard)
├── build_index.py          # CLI to (re)build the FAISS index
├── data/                   # Knowledge base (.txt files)
├── src/
│   ├── document_loader.py  # Load & tag .txt documents
│   ├── text_splitter.py    # Chunk documents with overlap
│   ├── embeddings.py       # Local sentence-transformer embeddings
│   ├── vector_store.py     # Build/save/load/search FAISS index
│   ├── retriever.py        # Query → retrieved chunks → LLM context
│   ├── llm.py               # Gemini integration + grounded prompt
│   ├── geocoding.py         # City name → coordinates
│   ├── weather_api.py       # Current + hourly weather
│   ├── air_quality_api.py   # Current + hourly air quality
│   └── data_processor.py    # Raw API data → display-ready + LLM-ready
├── requirements.txt
└── .env.example             # Copy to .env and add your Gemini key
```

## 🚀 Getting Started

### 1. Install dependencies

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (use `source .venv/bin/activate` on macOS/Linux)
pip install -r requirements.txt
```

### 2. Add your Gemini API key

```bash
copy .env.example .env        # Windows (use `cp` on macOS/Linux)
```

Then edit `.env` and set:

```
LLM_API_KEY=your_gemini_api_key_here
```

Get a free key at **https://aistudio.google.com/app/apikey** — no credit
card required.

### 3. Run the app

```bash
streamlit run app.py
```

Open **http://localhost:8501**. The FAISS index builds automatically on
first launch (cached in `vector_store/`, git-ignored). To rebuild it
manually — e.g. after editing files in `data/` — run:

```bash
python build_index.py
```

## 💡 Usage

- **Ask the Assistant tab** — type a question about climate, air quality,
  greenhouse gases, sustainability, extreme weather, or environmental
  health. Expand **📚 Sources** under any answer to see exactly which
  knowledge-base chunks it drew from and their similarity scores.
- **Live Dashboard tab** — search a city in the sidebar to see current
  conditions and 24-hour weather/air-quality trend charts.
- **Include live data in AI answers** (sidebar toggle) — when a location
  is set, the assistant blends real-time readings for that city into its
  answer, explicitly labelled as live data rather than knowledge-base
  fact.

## ⚠️ Design Notes & Limitations

- **Strict grounding by design.** The system prompt instructs the model
  to answer *only* from retrieved context and explicitly say when it
  can't. This makes answers trustworthy and traceable, but narrower and
  less "conversational" than a general-purpose assistant — it won't draw
  on broad world knowledge the way ChatGPT or Claude do by default.
- **Small, curated knowledge base.** Seven topic files (~28 KB) chunked
  into ~60 pieces. Answers are only as complete as the underlying text —
  add more `.txt` files to `data/` to broaden coverage.
- **Retrieval runs locally and free**; only answer generation depends on
  a Gemini API key and its rate limits/quota.
- **Without an API key**, the app still runs — retrieval and source
  citation work normally, and the assistant explains how to enable
  AI-generated answers instead of failing.

## 🗺️ Possible Next Steps

- Loosen the grounding prompt to blend retrieved context with general
  model knowledge for more fluent, explanatory answers.
- Expand the knowledge base with more topics/depth.
- Add a reranker or increase `top_k` / chunk size for richer context.
- Add automated tests for the retrieval and data-processing pipeline.
