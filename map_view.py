"""Google Maps JavaScript API üzerinde rota ve durakları gösteren HTML üreticisi."""

from __future__ import annotations

import html
import json
from typing import Any


def build_google_map_html(
    markers: list[dict[str, Any]],
    browser_api_key: str,
    encoded_polyline: str | None = None,
    fallback_path: list[tuple[float, float]] | None = None,
) -> str:
    """Google taban haritası üzerinde işaretçileri ve rota çizgisini oluşturur.

    Google Maps Platform içerikleri, Google dışı haritaların üzerinde gösterilmemelidir.
    Bu nedenle bu görünüm Folium/OpenStreetMap yerine Google Maps JavaScript API kullanır.
    """
    if not browser_api_key or not browser_api_key.strip():
        raise ValueError("Google Maps JavaScript API anahtarı tanımlanmamış.")
    if not markers:
        raise ValueError("Harita için en az bir konum gereklidir.")
    if not encoded_polyline and not fallback_path:
        raise ValueError("Harita için rota geometrisi veya yedek rota noktaları gereklidir.")

    marker_json = json.dumps(markers, ensure_ascii=False).replace("<", "\\u003c")
    fallback_json = json.dumps(fallback_path or [], ensure_ascii=False)
    encoded_json = json.dumps(encoded_polyline or "", ensure_ascii=False)
    safe_key = html.escape(browser_api_key.strip(), quote=True)

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    html, body, #map {{ height: 100%; width: 100%; margin: 0; padding: 0; }}
    body {{ font-family: Arial, sans-serif; }}
  </style>
</head>
<body>
  <div id="map" aria-label="Uşak mahalleleri rota haritası"></div>
  <script>
    const markers = {marker_json};
    const encodedPolyline = {encoded_json};
    const fallbackPath = {fallback_json};

    function initMap() {{
      const map = new google.maps.Map(document.getElementById("map"), {{
        center: {{ lat: markers[0].lat, lng: markers[0].lng }},
        zoom: 12,
        mapTypeControl: true,
        streetViewControl: false,
        fullscreenControl: true
      }});

      const bounds = new google.maps.LatLngBounds();
      markers.forEach((item, index) => {{
        const position = {{ lat: item.lat, lng: item.lng }};
        bounds.extend(position);
        const marker = new google.maps.Marker({{
          position,
          map,
          title: `${{index + 1}}. ${{item.name}}`,
          label: String(index + 1)
        }});
        const info = new google.maps.InfoWindow({{
          content: `<div><strong>${{escapeHtml(item.name)}}</strong><br>${{escapeHtml(item.address)}}</div>`
        }});
        marker.addListener("click", () => info.open({{ anchor: marker, map }}));
      }});

      let routePath = [];
      if (encodedPolyline) {{
        routePath = google.maps.geometry.encoding.decodePath(encodedPolyline);
      }} else {{
        routePath = fallbackPath.map(point => ({{ lat: point[0], lng: point[1] }}));
      }}

      if (routePath.length > 1) {{
        const route = new google.maps.Polyline({{
          path: routePath,
          geodesic: false,
          strokeColor: "#d62728",
          strokeOpacity: 0.9,
          strokeWeight: 5,
          map
        }});
        routePath.forEach(point => bounds.extend(point));
      }}

      map.fitBounds(bounds);
    }}

    function escapeHtml(value) {{
      return String(value).replace(/[&<>\"']/g, character => ({{
        "&": "&amp;", "<": "&lt;", ">": "&gt;", "\\\"": "&quot;", "'": "&#39;"
      }}[character]));
    }}

    window.initMap = initMap;
  </script>
  <script async defer src="https://maps.googleapis.com/maps/api/js?key={safe_key}&libraries=geometry&callback=initMap"></script>
</body>
</html>"""
