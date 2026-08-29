"""
src/data_processor.py

Converts raw API responses into Pandas DataFrames and structured
summaries ready for Plotly charts and the Streamlit dashboard.

Clearly distinguishes:
    - Raw API measurements (labelled as such)
    - Qualitative status labels derived from documented WHO thresholds
"""

import pandas as pd
import numpy as np
from typing import Optional


# ─────────────────────────────────────────────────────────────────────────────
# Weather helpers
# ─────────────────────────────────────────────────────────────────────────────

def process_current_weather(weather_data: dict) -> Optional[dict]:
    """
    Clean and format current weather data for display.

    Parameters
    ----------
    weather_data : dict — raw output from get_current_weather()

    Returns
    -------
    dict with display-ready values, or None if data contains an error.
    """
    if not weather_data or "error" in weather_data:
        return None

    def _round(val, decimals=1):
        if val is None:
            return "N/A"
        return round(float(val), decimals)

    return {
        "temperature_c": _round(weather_data.get("temperature_2m")),
        "feels_like_c": _round(weather_data.get("apparent_temperature")),
        "humidity_pct": weather_data.get("relative_humidity_2m", "N/A"),
        "wind_speed_kmh": _round(weather_data.get("wind_speed_10m")),
        "wind_direction_deg": _round(weather_data.get("wind_direction_10m")),
        "pressure_hpa": _round(weather_data.get("surface_pressure")),
        "precipitation_mm": _round(weather_data.get("precipitation")),
        "weather_description": weather_data.get("weather_description", "Unknown"),
        "weather_code": weather_data.get("weather_code", -1),
    }


def build_hourly_weather_df(hourly_data: dict) -> Optional[pd.DataFrame]:
    """
    Convert hourly weather API response into a Pandas DataFrame.

    Parameters
    ----------
    hourly_data : dict — raw output from get_hourly_weather()

    Returns
    -------
    pd.DataFrame with columns:
        time, temperature_c, humidity_pct, wind_speed_kmh
    or None on error.
    """
    if not hourly_data or "error" in hourly_data:
        return None

    times = hourly_data.get("times", [])
    if not times:
        return None

    df = pd.DataFrame({
        "time": pd.to_datetime(times),
        "temperature_c": pd.to_numeric(hourly_data.get("temperature", []), errors="coerce"),
        "humidity_pct": pd.to_numeric(hourly_data.get("humidity", []), errors="coerce"),
        "wind_speed_kmh": pd.to_numeric(hourly_data.get("wind_speed", []), errors="coerce"),
    })

    df.dropna(subset=["time"], inplace=True)
    return df


# ─────────────────────────────────────────────────────────────────────────────
# Air quality helpers
# ─────────────────────────────────────────────────────────────────────────────

def process_current_air_quality(aq_data: dict) -> Optional[dict]:
    """
    Clean and format current air-quality measurements for display.

    Parameters
    ----------
    aq_data : dict — raw output from get_current_air_quality()

    Returns
    -------
    dict with display-ready values, or None if data contains an error.
    """
    if not aq_data or "error" in aq_data:
        return None

    def _fmt(val, decimals=1):
        if val is None:
            return "N/A"
        try:
            return round(float(val), decimals)
        except (TypeError, ValueError):
            return "N/A"

    return {
        # Raw API measurements — labelled clearly
        "pm2_5_ugm3": _fmt(aq_data.get("pm2_5")),
        "pm10_ugm3": _fmt(aq_data.get("pm10")),
        "co_ugm3": _fmt(aq_data.get("carbon_monoxide")),
        "no2_ugm3": _fmt(aq_data.get("nitrogen_dioxide")),
        "so2_ugm3": _fmt(aq_data.get("sulphur_dioxide")),
        "o3_ugm3": _fmt(aq_data.get("ozone")),
        # Qualitative status derived from WHO 2021 thresholds
        "pm2_5_status": aq_data.get("pm2_5_status", "N/A"),
        "pm10_status": aq_data.get("pm10_status", "N/A"),
    }


def build_hourly_aq_df(hourly_data: dict) -> Optional[pd.DataFrame]:
    """
    Convert hourly air-quality API response into a Pandas DataFrame.

    Parameters
    ----------
    hourly_data : dict — raw output from get_hourly_air_quality()

    Returns
    -------
    pd.DataFrame with columns:
        time, pm2_5, pm10, ozone, no2, carbon_monoxide, sulphur_dioxide
    or None on error.
    """
    if not hourly_data or "error" in hourly_data:
        return None

    times = hourly_data.get("times", [])
    if not times:
        return None

    df = pd.DataFrame({
        "time": pd.to_datetime(times),
        "pm2_5": pd.to_numeric(hourly_data.get("pm2_5", []), errors="coerce"),
        "pm10": pd.to_numeric(hourly_data.get("pm10", []), errors="coerce"),
        "ozone": pd.to_numeric(hourly_data.get("ozone", []), errors="coerce"),
        "no2": pd.to_numeric(hourly_data.get("no2", []), errors="coerce"),
        "carbon_monoxide": pd.to_numeric(hourly_data.get("carbon_monoxide", []), errors="coerce"),
        "sulphur_dioxide": pd.to_numeric(hourly_data.get("sulphur_dioxide", []), errors="coerce"),
    })

    df.dropna(subset=["time"], inplace=True)
    return df


def compute_aq_summary_stats(df: pd.DataFrame, column: str) -> dict:
    """
    Compute basic descriptive statistics for a pollutant time series.

    Parameters
    ----------
    df     : pd.DataFrame — hourly AQ data
    column : str          — column name (e.g., "pm2_5")

    Returns
    -------
    dict with keys: mean, min, max, std (all rounded to 2 decimal places)
    """
    if df is None or column not in df.columns:
        return {"mean": "N/A", "min": "N/A", "max": "N/A", "std": "N/A"}

    series = df[column].dropna()
    if series.empty:
        return {"mean": "N/A", "min": "N/A", "max": "N/A", "std": "N/A"}

    return {
        "mean": round(float(series.mean()), 2),
        "min": round(float(series.min()), 2),
        "max": round(float(series.max()), 2),
        "std": round(float(series.std()), 2),
    }


# ─────────────────────────────────────────────────────────────────────────────
# LLM live-data formatting
# ─────────────────────────────────────────────────────────────────────────────

def format_live_data_for_llm(
    weather: Optional[dict],
    air_quality: Optional[dict],
    location_name: str,
) -> str:
    """
    Format processed weather + air-quality data into a compact text block
    for injection into the LLM prompt as real-time "LIVE DATA".

    Parameters
    ----------
    weather       : dict or None — output of process_current_weather()
    air_quality   : dict or None — output of process_current_air_quality()
    location_name : str          — display name of the location

    Returns
    -------
    str — formatted text block, or "" if both inputs are None
    """
    if not weather and not air_quality:
        return ""

    lines = [f"Location: {location_name}"]

    if weather:
        lines.append(
            f"Temperature: {weather['temperature_c']}°C "
            f"(feels like {weather['feels_like_c']}°C), "
            f"Humidity: {weather['humidity_pct']}%, "
            f"Wind: {weather['wind_speed_kmh']} km/h, "
            f"Condition: {weather['weather_description']}"
        )

    if air_quality:
        lines.append(
            f"PM2.5: {air_quality['pm2_5_ugm3']} μg/m³ ({air_quality['pm2_5_status']}), "
            f"PM10: {air_quality['pm10_ugm3']} μg/m³ ({air_quality['pm10_status']}), "
            f"Ozone: {air_quality['o3_ugm3']} μg/m³, "
            f"NO2: {air_quality['no2_ugm3']} μg/m³"
        )

    return "\n".join(lines)
