"""Google Maps Geocoding ve Routes API yardımcı fonksiyonları."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
import requests

GEOCODING_URL = "https://maps.googleapis.com/maps/api/geocode/json"
ROUTE_MATRIX_URL = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
COMPUTE_ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
REQUEST_TIMEOUT = 30
MAX_ROUTE_MATRIX_ELEMENTS = 625
MAX_INTERMEDIATE_WAYPOINTS = 25


def _waypoint(lat: float, lng: float) -> dict[str, Any]:
    """Routes API'nin beklediği koordinat tabanlı waypoint nesnesini üretir."""
    return {
        "waypoint": {
            "location": {
                "latLng": {"latitude": float(lat), "longitude": float(lng)}
            }
        }
    }


# Google bir mahalleyi bulamadığında çoğu zaman ilçe veya il merkezini döndürür.
# Bu türlerdeki eşleşmeler mahalle konumu sayılmaz.
GENERIC_RESULT_TYPES = {
    "administrative_area_level_1",
    "administrative_area_level_2",
    "country",
    "postal_code",
}
DUPLICATE_DISTANCE_METERS = 30.0


def get_coordinates(
    names: Sequence[str],
    api_key: str,
    city: str = "Uşak",
    district: str = "Merkez",
    queries: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Mahalle adreslerini Geocoding API ile koordinatlara dönüştürür.

    Google'ın ilk eşleşmesi kullanılır; dönen biçimlendirilmiş adres ve eşleşme
    türü arayüzde gösterilir. Kullanıcı bu sonuçları algoritmadan önce kontrol etmelidir.
    """
    if not api_key or not api_key.strip():
        raise ValueError("Google Maps API anahtarı bulunamadı.")
    if not names:
        raise ValueError("Konum listesi boş olamaz.")
    if len(set(names)) != len(names):
        raise ValueError("Konum listesinde yinelenen mahalle adı bulunuyor.")

    rows: list[dict[str, Any]] = []
    for name in names:
        # locations.py içindeki ADRES_SORGULARI ile mahalleye özel sorgu verilebilir.
        address_query = (queries or {}).get(name) or f"{name}, {district}, {city}, Türkiye"
        try:
            response = requests.get(
                GEOCODING_URL,
                params={
                    "address": address_query,
                    "key": api_key,
                    "language": "tr",
                    "region": "tr",
                },
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise RuntimeError(
                f"'{name}' için Geocoding isteği başarısız oldu: {exc}"
            ) from exc
        except ValueError as exc:
            raise RuntimeError(f"'{name}' için Geocoding yanıtı JSON olarak okunamadı.") from exc

        status = payload.get("status")
        results = payload.get("results") or []
        if status != "OK" or not results:
            detail = payload.get("error_message", status or "Bilinmeyen hata")
            raise RuntimeError(
                f"'{name}' adresi Google Maps'te bulunamadı. API durumu: {detail}. "
                "Geocoding API etkinliğini ve adres yazımını kontrol edin."
            )

        result = results[0]
        geometry = result.get("geometry") or {}
        location = geometry.get("location") or {}
        if "lat" not in location or "lng" not in location:
            raise RuntimeError(f"'{name}' için Google Maps geçerli koordinat döndürmedi.")

        formatted_address = result.get("formatted_address", "")
        if city.casefold() not in formatted_address.casefold():
            raise RuntimeError(
                f"'{name}' için dönen adres {city} sınırları içinde görünmüyor: "
                f"{formatted_address or 'Adres bilgisi yok'}. Konum listesini kontrol edin."
            )

        rows.append(
            {
                "name": name,
                "lat": float(location["lat"]),
                "lng": float(location["lng"]),
                "address": formatted_address,
                "place_id": result.get("place_id", ""),
                "location_type": geometry.get("location_type", ""),
                "query": address_query,
                "partial_match": bool(result.get("partial_match", False)),
                "types": ", ".join(result.get("types") or []),
            }
        )

    return pd.DataFrame(rows)


def _haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """İki koordinat arasındaki kuş uçuşu mesafeyi metre cinsinden verir (yalnızca kontrol için)."""
    r = 6_371_000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp, dl = p2 - p1, np.radians(lng2 - lng1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return float(2 * r * np.arcsin(np.sqrt(a)))


def find_location_problems(locations: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Geocoding sonuçlarındaki sorunları (hatalar, uyarılar) olarak döndürür.

    Hata: iki farklı mahalle aynı noktaya eşleşmiş. Bu durumda aralarındaki sürüş
    mesafesi 0 olur ve mesafe matrisi kurulamaz.
    Uyarı: Google mahalleyi bulamayıp ilçe/il geneline veya kısmi eşleşmeye düşmüş.
    """
    errors: list[str] = []
    warnings: list[str] = []
    rows = list(locations.itertuples(index=False))

    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            gap = _haversine_m(rows[i].lat, rows[i].lng, rows[j].lat, rows[j].lng)
            if gap < DUPLICATE_DISTANCE_METERS:
                errors.append(
                    f"**{rows[i].name}** ve **{rows[j].name}** aynı noktaya eşleşti "
                    f"({gap:.0f} m arayla; adres: {rows[i].address})."
                )

    for row in rows:
        types = set(str(getattr(row, "types", "")).split(", ")) - {""}
        base_name = str(row.name).replace(" Mahallesi", "").strip()
        if base_name.casefold() not in str(row.address).casefold():
            warnings.append(
                f"**{row.name}** için dönen adres mahalle adını içermiyor; yanlış yere "
                f"eşleşmiş olabilir: {row.address}"
            )
        elif types & GENERIC_RESULT_TYPES:
            warnings.append(
                f"**{row.name}** mahalle olarak bulunamadı; Google genel bir konum döndürdü: "
                f"{row.address}"
            )
        elif bool(getattr(row, "partial_match", False)):
            warnings.append(
                f"**{row.name}** için yalnızca kısmi eşleşme bulundu: {row.address}"
            )

    return errors, warnings


def get_route_matrices(
    locations: pd.DataFrame, api_key: str
) -> tuple[np.ndarray, np.ndarray]:
    """Yönlü sürüş mesafesi (km) ve tahmini süre (dakika) matrislerini üretir.

    15 konum için 15 × 15 = 225 origin-destination elemanı tek Compute Route
    Matrix isteğinde hesaplanır. i → j ile j → i değerleri farklı olabilir.
    """
    required_columns = {"lat", "lng", "name"}
    missing = required_columns.difference(locations.columns)
    if missing:
        raise ValueError(
            f"Konum tablosunda gerekli sütunlar eksik: {', '.join(sorted(missing))}"
        )
    if not api_key or not api_key.strip():
        raise ValueError("Google Maps API anahtarı bulunamadı.")
    if len(locations) < 2:
        raise ValueError("Mesafe matrisi için en az iki konum gereklidir.")

    n = len(locations)
    if n * n > MAX_ROUTE_MATRIX_ELEMENTS:
        raise ValueError(
            f"Tek istekte en fazla {MAX_ROUTE_MATRIX_ELEMENTS} rota elemanı hesaplanabilir; "
            f"{n} konum için {n * n} eleman gerekiyor. Konumları daha küçük gruplara bölün."
        )

    coordinates = locations[["lat", "lng"]].to_numpy(dtype=float)
    if not np.all(np.isfinite(coordinates)):
        raise ValueError("Konum tablosunda geçersiz enlem/boylam değeri bulunuyor.")
    if np.any(coordinates[:, 0] < -90) or np.any(coordinates[:, 0] > 90):
        raise ValueError("Enlem değerleri -90 ile 90 arasında olmalıdır.")
    if np.any(coordinates[:, 1] < -180) or np.any(coordinates[:, 1] > 180):
        raise ValueError("Boylam değerleri -180 ile 180 arasında olmalıdır.")

    points = [_waypoint(row.lat, row.lng) for row in locations.itertuples(index=False)]
    body = {
        "origins": points,
        "destinations": points,
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_UNAWARE",
        "units": "METRIC",
        "languageCode": "tr-TR",
        "regionCode": "TR",
    }
    headers = {
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "originIndex,destinationIndex,status,condition,distanceMeters,duration"
        ),
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(
            ROUTE_MATRIX_URL, json=body, headers=headers, timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        elements = response.json()
    except requests.HTTPError as exc:
        detail = exc.response.text[:1000] if exc.response is not None else str(exc)
        raise RuntimeError(
            "Google Routes API mesafe matrisi isteği reddedildi. Routes API, API anahtarı "
            f"ve faturalandırma ayarlarını kontrol edin. Ayrıntı: {detail}"
        ) from exc
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(
            f"Google Routes API yanıtı alınamadı veya çözümlenemedi: {exc}"
        ) from exc

    if not isinstance(elements, list):
        raise RuntimeError("Routes API beklenen mesafe matrisi yanıtını döndürmedi.")

    distance_matrix = np.full((n, n), np.nan, dtype=float)
    duration_matrix = np.full((n, n), np.nan, dtype=float)
    np.fill_diagonal(distance_matrix, 0.0)
    np.fill_diagonal(duration_matrix, 0.0)

    for element in elements:
        if not isinstance(element, dict):
            continue
        i = element.get("originIndex")
        j = element.get("destinationIndex")
        if not isinstance(i, int) or not isinstance(j, int):
            continue
        if not (0 <= i < n and 0 <= j < n) or i == j:
            continue

        status = element.get("status") or {}
        status_code = status.get("code", 0) if isinstance(status, dict) else None
        condition = element.get("condition")
        # Routes API, değeri 0 olan alanları yanıttan çıkarır (proto3 JSON). Rota varsa
        # eksik distanceMeters 0 metre demektir; aşağıdaki sıfır mesafe kontrolüne düşer.
        distance_meters = element.get("distanceMeters")
        if distance_meters is None and condition == "ROUTE_EXISTS":
            distance_meters = 0
        duration_text = element.get("duration") or ("0s" if condition == "ROUTE_EXISTS" else None)
        if (
            status_code not in (0, None)
            or condition != "ROUTE_EXISTS"
            or distance_meters is None
            or not duration_text
        ):
            origin_name = locations.iloc[i]["name"]
            destination_name = locations.iloc[j]["name"]
            raise RuntimeError(
                f"{origin_name} → {destination_name} arasında geçerli sürüş rotası "
                f"bulunamadı (condition={condition}, status={status})."
            )

        try:
            distance_km = float(distance_meters) / 1000.0
            duration_seconds = float(str(duration_text).removesuffix("s"))
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                f"{locations.iloc[i]['name']} → {locations.iloc[j]['name']} için "
                "Google Maps geçersiz mesafe/süre değeri döndürdü."
            ) from exc

        if not np.isfinite(distance_km) or not np.isfinite(duration_seconds):
            raise RuntimeError("Google Maps sonlu olmayan mesafe veya süre değeri döndürdü.")
        if distance_km <= 0 or duration_seconds <= 0:
            raise RuntimeError(
                f"{locations.iloc[i]['name']} → {locations.iloc[j]['name']} arasında "
                "sıfır mesafe/süre döndürüldü. Bu iki mahalle büyük olasılıkla Geocoding'de "
                "aynı noktaya eşleşti. locations.py içindeki ADRES_SORGULARI ile daha belirgin "
                "bir adres verin veya mahalleyi değiştirin."
            )

        distance_matrix[i, j] = distance_km
        duration_matrix[i, j] = duration_seconds / 60.0

    missing_pairs = np.argwhere(
        ~np.isfinite(distance_matrix) | ~np.isfinite(duration_matrix)
    )
    if len(missing_pairs):
        i, j = missing_pairs[0]
        raise RuntimeError(
            "Google Maps tüm konum çiftleri için mesafe ve süre döndürmedi. "
            f"Eksik örnek: {locations.iloc[i]['name']} → {locations.iloc[j]['name']}."
        )

    return distance_matrix, duration_matrix


def get_distance_matrix(locations: pd.DataFrame, api_key: str) -> np.ndarray:
    """Geriye dönük kullanım için yalnızca sürüş mesafesi matrisini döndürür."""
    distance_matrix, _ = get_route_matrices(locations, api_key)
    return distance_matrix


def get_route_polyline(
    locations: pd.DataFrame, tour: Sequence[int], api_key: str
) -> str:
    """Verilen durak sırasını takip eden sürüş yolunun encoded polyline'ını alır."""
    n = len(locations)
    if not api_key or not api_key.strip():
        raise ValueError("Google Maps API anahtarı bulunamadı.")
    if len(tour) != n:
        raise ValueError("Tur, listedeki her konumu tam bir kez içermelidir.")
    if any(not isinstance(node, (int, np.integer)) or isinstance(node, bool) for node in tour):
        raise ValueError("Tur indisleri tam sayı olmalıdır.")
    normalized_tour = [int(node) for node in tour]
    if sorted(normalized_tour) != list(range(n)):
        raise ValueError("Tur, 0 ile konum sayısı - 1 arasındaki her indisi bir kez içermelidir.")
    if len(normalized_tour) - 1 > MAX_INTERMEDIATE_WAYPOINTS:
        raise ValueError(
            f"Bu rota {MAX_INTERMEDIATE_WAYPOINTS} ara durak sınırını aşıyor."
        )

    ordered = locations.iloc[normalized_tour].reset_index(drop=True)
    origin_waypoint = {
        "location": {
            "latLng": {
                "latitude": float(ordered.iloc[0]["lat"]),
                "longitude": float(ordered.iloc[0]["lng"]),
            }
        }
    }
    intermediates = [
        {
            "location": {
                "latLng": {
                    "latitude": float(row.lat),
                    "longitude": float(row.lng),
                }
            }
        }
        for row in ordered.iloc[1:].itertuples(index=False)
    ]

    body = {
        "origin": origin_waypoint,
        "destination": origin_waypoint,
        "intermediates": intermediates,
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_UNAWARE",
        "polylineQuality": "OVERVIEW",
        "polylineEncoding": "ENCODED_POLYLINE",
        "optimizeWaypointOrder": False,
        "languageCode": "tr-TR",
        "units": "METRIC",
    }
    headers = {
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "routes.polyline.encodedPolyline,routes.distanceMeters,routes.duration",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(
            COMPUTE_ROUTES_URL, json=body, headers=headers, timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        payload = response.json()
    except requests.HTTPError as exc:
        detail = exc.response.text[:1000] if exc.response is not None else str(exc)
        raise RuntimeError(f"Sürüş rotası geometrisi alınamadı: {detail}") from exc
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(f"Sürüş rotası yanıtı çözümlenemedi: {exc}") from exc

    routes = payload.get("routes", [])
    if not routes or not routes[0].get("polyline", {}).get("encodedPolyline"):
        raise RuntimeError("Google Routes API harita üzerinde çizilecek rota geometrisi döndürmedi.")
    return routes[0]["polyline"]["encodedPolyline"]


def decode_polyline(encoded: str) -> list[tuple[float, float]]:
    """Google encoded polyline metnini (enlem, boylam) çiftlerine çözer."""
    if not isinstance(encoded, str) or not encoded:
        raise ValueError("Encoded polyline boş veya metin biçiminde değil.")

    points: list[tuple[float, float]] = []
    index = lat = lng = 0

    while index < len(encoded):
        deltas: list[int] = []
        for _ in range(2):
            result = shift = 0
            while True:
                if index >= len(encoded):
                    raise ValueError("Encoded polyline verisi bozuk veya yarım kalmış.")
                byte = ord(encoded[index]) - 63
                index += 1
                if byte < 0 or byte > 63:
                    raise ValueError("Encoded polyline geçersiz karakter içeriyor.")
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
                if shift > 60:
                    raise ValueError("Encoded polyline geçersiz uzunlukta.")
            delta = ~(result >> 1) if result & 1 else (result >> 1)
            deltas.append(delta)

        lat += deltas[0]
        lng += deltas[1]
        points.append((lat / 1e5, lng / 1e5))

    return points
