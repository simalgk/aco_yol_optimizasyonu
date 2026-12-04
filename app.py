"""Streamlit arayüzü: Uşak mahalleleri için ACO tabanlı rota optimizasyonu."""

from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from aco import run_aco
from config import get_google_maps_api_key, get_google_maps_browser_api_key
from locations import ADRES_SORGULARI, CITY, DISTRICT, MAHALLELER
from map_view import build_google_map_html
from maps_utils import (
    find_location_problems,
    get_coordinates,
    get_route_matrices,
    get_route_polyline,
)

st.set_page_config(
    page_title="Uşak Arıza Müdahale Rotası | ACO",
    page_icon="⚡",
    layout="wide",
)

st.title("⚡ Uşak Arıza Müdahale Rotası")
st.caption(
    "Senaryo 2 · 15 mahalle · Google Maps sürüş verileri · Karınca Kolonisi Algoritması"
)
st.markdown(
    "Elektrik arıza ekibinin Uşak Merkez'de belirlenen 15 mahalleye uğrayıp "
    "başlangıç noktasına döndüğü kapalı tur, Google Maps sürüş verileriyle optimize edilir."
)

api_key = get_google_maps_api_key()
# Ayrı bir tarayıcı anahtarı yoksa harita, tek anahtarla da çizilebilsin diye sunucu
# anahtarına düşülür. Bu durumda anahtarda Maps JavaScript API de etkin olmalıdır.
browser_api_key = get_google_maps_browser_api_key()
using_shared_key = browser_api_key is None and api_key is not None
if using_shared_key:
    browser_api_key = api_key
if not api_key:
    st.error("Google Maps API anahtarı bulunamadı.")
    st.markdown(
        "Proje ana dizininde `.env` dosyası oluşturup "
        "`GOOGLE_MAPS_API_KEY=API_ANAHTARINIZ` satırını ekleyin. Alternatif olarak "
        "`.streamlit/secrets.toml` dosyasını kullanabilirsiniz. Ayrıntılar README.md dosyasındadır."
    )
    st.stop()


def load_session_locations(key: str) -> pd.DataFrame:
    """Geocoding sonuçlarını yalnızca mevcut Streamlit oturumunun belleğinde tutar."""
    signature = (key, CITY, DISTRICT, tuple(MAHALLELER), tuple(sorted(ADRES_SORGULARI.items())))
    if st.session_state.get("maps_session_signature") != signature:
        locations = get_coordinates(
            MAHALLELER, api_key=key, city=CITY, district=DISTRICT, queries=ADRES_SORGULARI
        )
        st.session_state["maps_session_signature"] = signature
        st.session_state["maps_session_locations"] = locations
        for stale in (
            "maps_session_distances",
            "maps_session_durations",
            "route_polyline_cache",
            "route_polyline_cache_tour",
            "aco_result",
        ):
            st.session_state.pop(stale, None)
    return st.session_state["maps_session_locations"]


def load_session_matrices(locations: pd.DataFrame, key: str):
    """Mesafe/süre matrislerini oturum başına bir kez Routes API'den alır."""
    if "maps_session_distances" not in st.session_state:
        distances, durations = get_route_matrices(locations, api_key=key)
        st.session_state["maps_session_distances"] = distances
        st.session_state["maps_session_durations"] = durations
    return st.session_state["maps_session_distances"], st.session_state["maps_session_durations"]


def load_session_route_polyline(locations: pd.DataFrame, tour: tuple[int, ...], key: str) -> str:
    """Aynı rota için aynı Streamlit oturumu içinde rota geometrisini tekrar istemez."""
    cache_key = (key, tuple(tour))
    if st.session_state.get("route_polyline_cache_tour") != cache_key:
        encoded = get_route_polyline(locations, tour, api_key=key)
        st.session_state["route_polyline_cache"] = encoded
        st.session_state["route_polyline_cache_tour"] = cache_key
    return st.session_state["route_polyline_cache"]

if st.sidebar.button("🧹 Oturum verilerini temizle"):
    for session_key in (
        "maps_session_signature",
        "maps_session_locations",
        "maps_session_distances",
        "maps_session_durations",
        "route_polyline_cache",
        "route_polyline_cache_tour",
        "aco_result",
    ):
        st.session_state.pop(session_key, None)
    st.rerun()

GOOGLE_HELP = (
    "Google Cloud Console'da Geocoding API ve Routes API servislerinin etkin olduğunu, "
    "API anahtarının bu servislere erişebildiğini ve projenin faturalandırmasının açık "
    "olduğunu kontrol edin."
)

try:
    locations = load_session_locations(api_key)
except Exception as exc:
    st.error("Mahalle koordinatları alınırken hata oluştu.")
    st.exception(exc)
    st.info(GOOGLE_HELP)
    st.stop()

location_errors, location_warnings = find_location_problems(locations)

with st.expander(
    "📍 Konumlar ve Google Maps adres eşleşmeleri",
    expanded=bool(location_errors or location_warnings),
):
    st.caption(
        "Algoritmayı çalıştırmadan önce biçimlendirilmiş adresleri ve koordinatları kontrol edin. "
        "Google Geocoding API aynı veya benzer isimli farklı bir noktayı eşleştirebilir."
    )
    st.dataframe(
        locations[["name", "address", "lat", "lng", "location_type", "types"]],
        width="stretch",
        hide_index=True,
    )

for message in location_warnings:
    st.warning(message)
if location_errors:
    st.error(
        "Bazı mahalleler aynı koordinata eşleşti; aralarındaki sürüş mesafesi 0 olacağı için "
        "mesafe matrisi kurulamaz:\n\n" + "\n".join(f"- {m}" for m in location_errors)
    )
    st.info(
        "Çözüm: `locations.py` dosyasındaki `ADRES_SORGULARI` sözlüğüne bu mahalleler için daha "
        "belirgin bir arama metni yazın (ör. sokak veya cami/okul adıyla) ya da mahalleyi "
        "`MAHALLELER` listesinde başka bir mahalleyle değiştirin. Ardından soldaki "
        "**Oturum verilerini temizle** düğmesine basın."
    )
    st.stop()

try:
    distances, durations = load_session_matrices(locations, api_key)
except Exception as exc:
    st.error("Google Maps mesafe matrisi alınırken hata oluştu.")
    st.exception(exc)
    st.info(GOOGLE_HELP)
    st.stop()

st.sidebar.header("⚙️ ACO Parametreleri")
start_name = st.sidebar.selectbox("Başlangıç / bitiş mahallesi", MAHALLELER, index=0)
objective_label = st.sidebar.selectbox(
    "Optimize edilecek hedef",
    ["Sürüş mesafesi (km)", "Tahmini sürüş süresi (dk)"],
    index=1,
)
objective_matrix = distances if objective_label == "Sürüş mesafesi (km)" else durations
start_node = MAHALLELER.index(start_name)
n_ants = st.sidebar.slider("Karınca sayısı", min_value=5, max_value=100, value=30, step=5)
n_iter = st.sidebar.slider("İterasyon sayısı", min_value=10, max_value=500, value=150, step=10)
alpha = st.sidebar.slider("α · Feromon etkisi", min_value=0.1, max_value=5.0, value=1.0, step=0.1)
beta = st.sidebar.slider("β · Sezgisel bilgi etkisi", min_value=0.1, max_value=10.0, value=3.0, step=0.1)
rho = st.sidebar.slider("ρ · Buharlaşma oranı", min_value=0.05, max_value=0.95, value=0.5, step=0.05)
q = st.sidebar.slider("Q · Feromon sabiti", min_value=10, max_value=500, value=100, step=10)
seed = st.sidebar.number_input("Rastgelelik tohumu", min_value=0, max_value=999999, value=42, step=1)

current_settings = {
    "start_node": start_node,
    "objective_label": objective_label,
    "n_ants": n_ants,
    "n_iter": n_iter,
    "alpha": alpha,
    "beta": beta,
    "rho": rho,
    "q": q,
    "seed": int(seed),
}

metric1, metric2, metric3 = st.columns(3)
metric1.metric("Konum sayısı", len(locations))
metric2.metric("Mesafe matrisi", f"{distances.shape[0]} × {distances.shape[1]}")
metric3.metric("Optimizasyon hedefi", "Mesafe" if objective_label == "Sürüş mesafesi (km)" else "Süre")

if st.button("🚀 En iyi rotayı bul", type="primary", width="stretch"):
    try:
        with st.spinner("Karınca kolonisi rotaları araştırıyor..."):
            tour, best_cost, history = run_aco(
                objective_matrix,
                n_ants=n_ants,
                n_iter=n_iter,
                alpha=alpha,
                beta=beta,
                rho=rho,
                q=float(q),
                seed=int(seed),
                start_node=start_node,
            )
        st.session_state["aco_result"] = {
            "tour": tour,
            "objective_cost": best_cost,
            "history": history,
            "settings": current_settings.copy(),
        }
    except Exception as exc:
        st.error(f"Optimizasyon sırasında hata oluştu: {exc}")

result = st.session_state.get("aco_result")
if result and result.get("settings") != current_settings:
    st.info("Parametreler değişti. Yeni ayarlarla sonuç görmek için **En iyi rotayı bul** düğmesine basın.")
elif result:
    tour = result["tour"]
    best_objective_cost = result["objective_cost"]
    history = result["history"]
    best_distance = float(
        sum(distances[tour[i], tour[(i + 1) % len(tour)]] for i in range(len(tour)))
    )
    best_duration = float(
        sum(durations[tour[i], tour[(i + 1) % len(tour)]] for i in range(len(tour)))
    )

    st.divider()
    st.subheader("📊 Optimizasyon Sonucu")
    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("Toplam sürüş mesafesi", f"{best_distance:,.2f} km")
    metric2.metric("Tahmini toplam sürüş süresi", f"{best_duration:,.1f} dk")
    metric3.metric(
        "Optimize edilen hedef",
        f"{best_objective_cost:,.2f} {'km' if objective_label == 'Sürüş mesafesi (km)' else 'dk'}",
    )

    route_names = [locations.iloc[index]["name"] for index in tour]
    st.markdown("**Bulunan tur:**")
    st.write(" → ".join(route_names + [route_names[0]]))

    route_rows = []
    for order, current in enumerate(tour):
        next_node = tour[(order + 1) % len(tour)]
        route_rows.append(
            {
                "Sıra": order + 1,
                "Çıkış": locations.iloc[current]["name"],
                "Varış": locations.iloc[next_node]["name"],
                "Sürüş mesafesi (km)": round(float(distances[current, next_node]), 2),
                "Tahmini süre (dk)": round(float(durations[current, next_node]), 1),
            }
        )

    left, right = st.columns([1.3, 1])
    with left:
        st.markdown("#### 🗺️ Sürüş rotası")
        if not browser_api_key:
            st.warning(
                "Rota haritasını göstermek için `.env` dosyasına "
                "`GOOGLE_MAPS_MAPS_JS_API_KEY` ekleyin. Bu anahtarda Maps JavaScript API "
                "etkin olmalı ve HTTP referrer kısıtlaması tanımlanmalıdır."
            )
        else:
            fallback_path = [
                (float(locations.iloc[node]["lat"]), float(locations.iloc[node]["lng"]))
                for node in tour + [tour[0]]
            ]
            try:
                encoded = load_session_route_polyline(locations, tuple(tour), api_key)
                map_html = build_google_map_html(
                    markers=[
                        {
                            "lat": float(locations.iloc[node]["lat"]),
                            "lng": float(locations.iloc[node]["lng"]),
                            "name": str(locations.iloc[node]["name"]),
                            "address": str(locations.iloc[node]["address"]),
                        }
                        for node in tour
                    ],
                    browser_api_key=browser_api_key,
                    encoded_polyline=encoded,
                )
            except Exception as exc:
                st.warning(
                    "Google Maps yol geometrisi alınamadı. Haritada kesikli düz bağlantı "
                    "gösteriliyor; bu çizgi gerçek yol güzergâhı değildir. Mesafe/süre hesabı "
                    f"Routes API matrisiyle yapılmıştır. Ayrıntı: {exc}"
                )
                map_html = build_google_map_html(
                    markers=[
                        {
                            "lat": float(locations.iloc[node]["lat"]),
                            "lng": float(locations.iloc[node]["lng"]),
                            "name": str(locations.iloc[node]["name"]),
                            "address": str(locations.iloc[node]["address"]),
                        }
                        for node in tour
                    ],
                    browser_api_key=browser_api_key,
                    fallback_path=fallback_path,
                )
            # Yeni Streamlit sürümlerinde st.iframe, eskilerde components.html kullanılır.
            if hasattr(st, "iframe"):
                st.iframe(map_html, height=560)
            else:
                components.html(map_html, height=560, scrolling=False)
            if using_shared_key:
                st.caption(
                    "Harita, `GOOGLE_MAPS_API_KEY` ile çiziliyor. Daha güvenli kullanım için "
                    "HTTP referrer kısıtlamalı ayrı bir `GOOGLE_MAPS_MAPS_JS_API_KEY` tanımlayın."
                )

    with right:
        st.markdown("#### 📉 İterasyonlara göre en iyi maliyet")
        chart_title = (
            "En iyi maliyet (km)"
            if objective_label == "Sürüş mesafesi (km)"
            else "En iyi maliyet (dk)"
        )
        history_df = pd.DataFrame(
            {chart_title: history}, index=range(1, len(history) + 1)
        )
        history_df.index.name = "İterasyon"
        st.line_chart(history_df, width="stretch")
        st.caption(
            "Grafik, ilgili iterasyona kadar bulunan en iyi tur maliyetini gösterir. "
            "ACO sezgisel bir algoritmadır; küresel optimum garantisi vermez."
        )

    st.markdown("#### 🧭 Rota adımları")
    st.dataframe(pd.DataFrame(route_rows), width="stretch", hide_index=True)

with st.expander("📐 Mesafe ve süre matrisleri"):
    matrix_df = pd.DataFrame(
        distances, index=locations["name"], columns=locations["name"]
    )
    st.markdown("**Sürüş mesafesi matrisi (km)**")
    st.dataframe(matrix_df.round(2), width="stretch")
    duration_df = pd.DataFrame(
        durations, index=locations["name"], columns=locations["name"]
    )
    st.markdown("**Tahmini sürüş süresi matrisi (dakika)**")
    st.dataframe(duration_df.round(1), width="stretch")
    st.caption(
        "Satırlar çıkış, sütunlar varış noktasıdır. Tek yönler ve yol ağı nedeniyle "
        "i → j ile j → i değerleri farklı olabilir."
    )

st.divider()
st.caption(
    "Süre hedefinde Routes API'nin TRAFFIC_UNAWARE tahmini kullanılır; canlı trafik dahil değildir. "
    "Google Maps API kullanımı ücret ve kota kurallarına tabidir. ACO küresel optimum garantisi vermez."
)
