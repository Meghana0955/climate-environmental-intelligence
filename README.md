# 🌍 Climate & Environmental Intelligence

A Retrieval-Augmented Generation (RAG) assistant that answers environmental
science questions from a curated knowledge base, optionally grounded with
live weather and air-quality data for any city.

## How it works

- **Knowledge base** (`data/*.txt`) — curated notes on climate change,
  greenhouse gases, air quality, particulate matter, sustainability, extreme
  weather, and environmental health.
- **RAG pipeline** (`src/`) — documents are chunked
  (`text_splitter.py`), embedded locally with `all-MiniLM-L6-v2`
  (`embeddings.py`), and indexed in FAISS (`vector_store.py`). A query is
  embedded and matched against the index (`retriever.py`), and the
  retrieved chunks are passed to Google Gemini (`llm.py`) to generate a
  grounded answer.
- **Live data** (`geocoding.py`, `weather_api.py`, `air_quality_api.py`) —
  free, keyless Open-Meteo APIs resolve a city to coordinates and fetch
  current + hourly weather/air-quality readings, which can be injected into
  the LLM prompt as real-time context.
- **App** (`app.py`) — Streamlit UI with a chat interface for the assistant
  and a live dashboard with Plotly charts.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add a free Gemini API key
(https://aistudio.google.com/app/apikey):

```bash
copy .env.example .env
```

## Run

```bash
streamlit run app.py
```

The FAISS index is built automatically on first launch and cached in
`vector_store/` (git-ignored). To rebuild it manually — e.g. after editing
files in `data/` — run:

```bash
python build_index.py
```

## Notes

- Without an LLM API key, the app still runs: retrieval works normally and
  the assistant explains how to add a key instead of generating an answer.
- All live-data APIs (Open-Meteo geocoding, weather, air quality) are free
  and require no API key.
