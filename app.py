"""
app.py

Climate & Environmental Intelligence — Streamlit RAG Assistant

Two views:
    - Ask the Assistant : chat interface backed by a FAISS RAG pipeline
                           over the local environmental knowledge base,
                           optionally grounded with live data for a
                           selected location.
    - Live Dashboard    : current + hourly weather and air-quality
                           readings for any city, via Open-Meteo.
"""

import streamlit as st
import plotly.express as px

from src.document_loader import load_documents
from src.text_splitter import split_documents
from src.vector_store import (
    build_vector_store,
    save_vector_store,
    load_vector_store,
    vector_store_exists,
)
from src.retriever import retrieve_relevant_documents, format_context_for_llm
from src.llm import generate_answer, is_api_key_configured
from src.geocoding import geocode_city
from src.weather_api import get_current_weather, get_hourly_weather
from src.air_quality_api import get_current_air_quality, get_hourly_air_quality
from src.data_processor import (
    process_current_weather,
    build_hourly_weather_df,
    process_current_air_quality,
    build_hourly_aq_df,
    compute_aq_summary_stats,
    format_live_data_for_llm,
)

DATA_DIR = "data"
TOP_K = 4

st.set_page_config(
    page_title="Climate & Environmental Intelligence",
    page_icon="🌍",
    layout="wide",
)


# ─────────────────────────────────────────────────────────────────────────────
# Vector store — built once, cached across reruns
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner="Preparing knowledge base index...")
def get_vector_store():
    if vector_store_exists():
        index, metadata = load_vector_store()
        if index is not None:
            return index, metadata

    documents = load_documents(DATA_DIR)
    chunks = split_documents(documents)
    index, metadata = build_vector_store(chunks)
    save_vector_store(index, metadata)
    return index, metadata


def render_sources(chunks):
    with st.expander(f"📚 Sources ({len(chunks)})"):
        for src in chunks:
            st.markdown(
                f"**{src['title']}** — *{src['category']}* "
                f"(`{src['source']}`, similarity {src['similarity_score']:.2f})"
            )
            preview = src["text"][:300]
            if len(src["text"]) > 300:
                preview += "..."
            st.caption(preview)


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar — location search + settings
# ─────────────────────────────────────────────────────────────────────────────

if "location" not in st.session_state:
    st.session_state.location = None
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("📍 Location")
    city_input = st.text_input("City", placeholder="e.g., Bangalore, London, Tokyo")

    if st.button("Search", use_container_width=True) and city_input:
        with st.spinner("Looking up location..."):
            result = geocode_city(city_input)
        if result is None:
            st.error("City not found. Try a different spelling.")
        elif "error" in result:
            st.error(result["error"])
        else:
            st.session_state.location = result

    location = st.session_state.location
    if location:
        st.success(f"{location['display_name']}")
        if st.button("Clear location", use_container_width=True):
            st.session_state.location = None
            st.rerun()

    st.divider()
    include_live = st.checkbox(
        "Include live data in AI answers",
        value=True,
        disabled=location is None,
        help="When a location is set, live weather & air-quality readings "
             "are added to the assistant's prompt as real-time context.",
    )

    st.divider()
    st.caption("**Status**")
    st.caption(f"{'✅' if is_api_key_configured() else '⚠️'} LLM API key configured")
    st.caption(f"{'✅' if vector_store_exists() else '⏳'} Vector store built")


# ─────────────────────────────────────────────────────────────────────────────
# Main content
# ─────────────────────────────────────────────────────────────────────────────

st.title("🌍 Climate & Environmental Intelligence")
st.caption(
    "Ask questions grounded in a curated environmental knowledge base, "
    "optionally enriched with live weather & air-quality data for a location "
    "of your choice."
)

tab_chat, tab_dashboard = st.tabs(["💬 Ask the Assistant", "📊 Live Dashboard"])

# ── Ask the Assistant ───────────────────────────────────────────────────────

with tab_chat:
    index, metadata = get_vector_store()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("sources"):
                render_sources(msg["sources"])

    question = st.chat_input(
        "Ask about climate change, air quality, greenhouse gases, sustainability..."
    )

    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                chunks = retrieve_relevant_documents(question, index, metadata, top_k=TOP_K)
                context = format_context_for_llm(chunks)

                live_data_str = None
                if include_live and location:
                    w_raw = get_current_weather(location["latitude"], location["longitude"])
                    a_raw = get_current_air_quality(location["latitude"], location["longitude"])
                    live_data_str = format_live_data_for_llm(
                        process_current_weather(w_raw),
                        process_current_air_quality(a_raw),
                        location["display_name"],
                    )

                answer = generate_answer(question, context, live_data_str)

            st.markdown(answer)
            if chunks:
                render_sources(chunks)

        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "sources": chunks}
        )

    if not st.session_state.messages:
        st.info(
            "💡 Try asking: *\"What causes climate change?\"*, "
            "*\"How dangerous is PM2.5?\"*, or *\"What can I do to be more sustainable?\"*"
        )

# ── Live Dashboard ──────────────────────────────────────────────────────────

with tab_dashboard:
    if not location:
        st.info("Search for a city in the sidebar to view live weather and air quality data.")
    else:
        with st.spinner("Fetching live data..."):
            weather_raw = get_current_weather(location["latitude"], location["longitude"])
            aq_raw = get_current_air_quality(location["latitude"], location["longitude"])
            hourly_weather_raw = get_hourly_weather(location["latitude"], location["longitude"])
            hourly_aq_raw = get_hourly_air_quality(location["latitude"], location["longitude"])

        weather = process_current_weather(weather_raw)
        aq = process_current_air_quality(aq_raw)

        if weather is None and aq is None:
            st.error("Unable to retrieve live data for this location right now.")
        else:
            st.subheader(f"Current conditions — {location['display_name']}")

            if weather:
                cols = st.columns(4)
                cols[0].metric("Temperature", f"{weather['temperature_c']}°C",
                                help=f"Feels like {weather['feels_like_c']}°C")
                cols[1].metric("Humidity", f"{weather['humidity_pct']}%")
                cols[2].metric("Wind Speed", f"{weather['wind_speed_kmh']} km/h")
                cols[3].metric("Condition", weather["weather_description"])
            else:
                st.warning(weather_raw.get("error", "Weather data unavailable."))

            if aq:
                cols2 = st.columns(4)
                cols2[0].metric("PM2.5", f"{aq['pm2_5_ugm3']} μg/m³", aq["pm2_5_status"])
                cols2[1].metric("PM10", f"{aq['pm10_ugm3']} μg/m³", aq["pm10_status"])
                cols2[2].metric("Ozone (O₃)", f"{aq['o3_ugm3']} μg/m³")
                cols2[3].metric("NO₂", f"{aq['no2_ugm3']} μg/m³")
            else:
                st.warning(aq_raw.get("error", "Air quality data unavailable."))

            st.divider()

            df_w = build_hourly_weather_df(hourly_weather_raw)
            df_aq = build_hourly_aq_df(hourly_aq_raw)

            chart_cols = st.columns(2)
            with chart_cols[0]:
                if df_w is not None:
                    fig = px.line(
                        df_w, x="time", y="temperature_c",
                        title="Hourly Temperature (°C)",
                        labels={"time": "", "temperature_c": "°C"},
                    )
                    st.plotly_chart(fig, use_container_width=True)
            with chart_cols[1]:
                if df_aq is not None:
                    fig2 = px.line(
                        df_aq, x="time", y=["pm2_5", "pm10"],
                        title="Hourly PM2.5 / PM10 (μg/m³)",
                        labels={"time": "", "value": "μg/m³", "variable": "Pollutant"},
                    )
                    st.plotly_chart(fig2, use_container_width=True)

            if df_aq is not None:
                stats = compute_aq_summary_stats(df_aq, "pm2_5")
                st.caption(
                    f"24h PM2.5 — mean {stats['mean']} · min {stats['min']} · "
                    f"max {stats['max']} · std {stats['std']} μg/m³"
                )
