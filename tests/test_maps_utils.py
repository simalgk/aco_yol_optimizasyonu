import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from maps_utils import decode_polyline, get_route_matrices, get_route_polyline


class TestPolylineDecoder(unittest.TestCase):
    def test_decodes_google_example(self):
        encoded = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
        points = decode_polyline(encoded)
        expected = [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]
        self.assertEqual(len(points), len(expected))
        for actual, target in zip(points, expected):
            self.assertAlmostEqual(actual[0], target[0], places=5)
            self.assertAlmostEqual(actual[1], target[1], places=5)

    def test_rejects_empty_polyline(self):
        with self.assertRaises(ValueError):
            decode_polyline("")

    def test_rejects_truncated_polyline(self):
        with self.assertRaises(ValueError):
            decode_polyline("_")


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class TestRouteMatrixParser(unittest.TestCase):
    def setUp(self):
        self.locations = pd.DataFrame(
            [
                {"name": "A", "lat": 38.0, "lng": 29.0},
                {"name": "B", "lat": 38.1, "lng": 29.1},
            ]
        )

    @patch("maps_utils.requests.post")
    def test_builds_directional_distance_and_duration_matrices(self, mock_post):
        mock_post.return_value = FakeResponse(
            [
                {"originIndex": 0, "destinationIndex": 0, "status": {}, "condition": "ROUTE_EXISTS"},
                {"originIndex": 0, "destinationIndex": 1, "status": {}, "condition": "ROUTE_EXISTS", "distanceMeters": 2400, "duration": "300s"},
                {"originIndex": 1, "destinationIndex": 0, "status": {}, "condition": "ROUTE_EXISTS", "distanceMeters": 3100, "duration": "420s"},
                {"originIndex": 1, "destinationIndex": 1, "status": {}, "condition": "ROUTE_EXISTS"},
            ]
        )

        distances, durations = get_route_matrices(self.locations, api_key="dummy-key")

        self.assertAlmostEqual(distances[0, 1], 2.4)
        self.assertAlmostEqual(distances[1, 0], 3.1)
        self.assertAlmostEqual(durations[0, 1], 5.0)
        self.assertAlmostEqual(durations[1, 0], 7.0)
        self.assertNotEqual(distances[0, 1], distances[1, 0])
        mock_post.assert_called_once()

    @patch("maps_utils.requests.post")
    def test_rejects_missing_route_pair(self, mock_post):
        mock_post.return_value = FakeResponse(
            [
                {"originIndex": 0, "destinationIndex": 0, "status": {}, "condition": "ROUTE_EXISTS"},
                {"originIndex": 0, "destinationIndex": 1, "status": {}, "condition": "ROUTE_EXISTS", "distanceMeters": 2400, "duration": "300s"},
                {"originIndex": 1, "destinationIndex": 1, "status": {}, "condition": "ROUTE_EXISTS"},
            ]
        )
        with self.assertRaises(RuntimeError):
            get_route_matrices(self.locations, api_key="dummy-key")

    @patch("maps_utils.requests.post")
    def test_rejects_duplicate_or_out_of_range_route_indices(self, mock_post):
        with self.assertRaises(ValueError):
            get_route_polyline(self.locations, [0, 0], api_key="dummy-key")
        with self.assertRaises(ValueError):
            get_route_polyline(self.locations, [0, 2], api_key="dummy-key")
        mock_post.assert_not_called()


if __name__ == "__main__":
    unittest.main()


class TestLocationProblems(unittest.TestCase):
    def test_duplicate_and_generic_matches_are_reported(self):
        import pandas as pd

        from maps_utils import find_location_problems

        locations = pd.DataFrame(
            {
                "name": ["A", "B", "C"],
                "lat": [38.67, 38.67, 38.69],
                "lng": [29.40, 29.40, 29.42],
                "address": ["Merkez/Uşak", "Merkez/Uşak", "C, Uşak"],
                "types": ["administrative_area_level_2, political", "", "neighborhood, political"],
                "partial_match": [False, True, False],
            }
        )
        errors, warnings = find_location_problems(locations)
        self.assertEqual(len(errors), 1)
        self.assertIn("A", errors[0])
        self.assertIn("B", errors[0])
        self.assertEqual(len(warnings), 2)

    def test_distinct_neighborhoods_have_no_problems(self):
        import pandas as pd

        from maps_utils import find_location_problems

        locations = pd.DataFrame(
            {
                "name": ["A", "B"],
                "lat": [38.67, 38.69],
                "lng": [29.40, 29.42],
                "address": ["A, Uşak", "B, Uşak"],
                "types": ["neighborhood", "neighborhood"],
                "partial_match": [False, False],
            }
        )
        self.assertEqual(find_location_problems(locations), ([], []))
