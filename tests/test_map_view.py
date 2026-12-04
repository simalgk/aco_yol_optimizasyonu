import unittest

from map_view import build_google_map_html


class TestGoogleMapView(unittest.TestCase):
    def test_builds_google_map_with_encoded_polyline(self):
        html = build_google_map_html(
            markers=[{"lat": 38.68, "lng": 29.4, "name": "Atatürk", "address": "Uşak"}],
            browser_api_key="test-browser-key",
            encoded_polyline="_p~iF~ps|U",
        )
        self.assertIn("maps.googleapis.com/maps/api/js", html)
        self.assertIn("geometry.encoding.decodePath", html)
        self.assertIn("Atatürk", html)

    def test_builds_google_map_with_fallback_path(self):
        html = build_google_map_html(
            markers=[{"lat": 38.68, "lng": 29.4, "name": "A", "address": "Uşak"}],
            browser_api_key="test-browser-key",
            fallback_path=[(38.68, 29.4), (38.69, 29.41)],
        )
        self.assertIn("fallbackPath", html)
        self.assertIn("maps.googleapis.com", html)

    def test_requires_browser_key(self):
        with self.assertRaises(ValueError):
            build_google_map_html(
                markers=[{"lat": 38.68, "lng": 29.4, "name": "A", "address": "Uşak"}],
                browser_api_key="",
                fallback_path=[(38.68, 29.4), (38.69, 29.41)],
            )


if __name__ == "__main__":
    unittest.main()
