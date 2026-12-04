"""Uygulama ayarları ve Google Maps API anahtarlarının okunması."""

import os

from dotenv import load_dotenv

load_dotenv()


def _get_secret(name: str) -> str | None:
    """Değeri önce ortam/.env, sonra Streamlit secrets içinden okumayı dener."""
    value = os.getenv(name, "").strip()
    if not value:
        try:
            import streamlit as st

            value = str(st.secrets.get(name, "")).strip()
        except Exception:
            value = ""
    if not value or value.startswith("YOUR_"):
        return None
    return value


def get_google_maps_api_key() -> str | None:
    """Sunucu anahtarı: Geocoding API ve Routes API isteklerinde kullanılır."""
    return _get_secret("GOOGLE_MAPS_API_KEY")


def get_google_maps_browser_api_key() -> str | None:
    """Tarayıcı anahtarı: yalnızca Google Maps JavaScript API için kullanılır."""
    return _get_secret("GOOGLE_MAPS_MAPS_JS_API_KEY")
