from datetime import datetime, timedelta, timezone

from django.test import SimpleTestCase

from .checkpoints import build_checkpoints, haversine_miles

DEPARTURE = datetime(2026, 12, 10, 14, 0, tzinfo=timezone.utc)
# One degree of longitude along the equator.
EQUATOR = [[0.0, 0.0], [1.0, 0.0]]


class HaversineTests(SimpleTestCase):
    def test_one_degree_at_equator(self):
        self.assertAlmostEqual(haversine_miles(0, 0, 0, 1), 69.09, places=1)

    def test_same_point_is_zero(self):
        self.assertEqual(haversine_miles(40, -100, 40, -100), 0)


class BuildCheckpointsTests(SimpleTestCase):
    def test_even_spacing_miles_positions_and_etas(self):
        cps = build_checkpoints(EQUATOR, 100, 6000, DEPARTURE, 25)
        self.assertEqual([c["mile"] for c in cps], [0, 25, 50, 75, 100])
        self.assertEqual([c["index"] for c in cps], [0, 1, 2, 3, 4])
        for cp, expected in zip(cps, [0, 0.25, 0.5, 0.75, 1.0]):
            self.assertAlmostEqual(cp["lng"], expected, places=6)
            self.assertAlmostEqual(cp["lat"], 0.0, places=6)
        self.assertEqual(cps[2]["eta"], DEPARTURE + timedelta(seconds=3000))
        self.assertEqual(cps[-1]["eta"], DEPARTURE + timedelta(seconds=6000))

    def test_non_multiple_route_ends_with_destination(self):
        cps = build_checkpoints(EQUATOR, 60, 3600, DEPARTURE, 25)
        self.assertEqual([c["mile"] for c in cps], [0, 25, 50, 60])
        self.assertEqual((cps[-1]["lat"], cps[-1]["lng"]), (0.0, 1.0))

    def test_exact_multiple_has_no_duplicate_destination(self):
        cps = build_checkpoints(EQUATOR, 50, 3000, DEPARTURE, 25)
        self.assertEqual([c["mile"] for c in cps], [0, 25, 50])

    def test_route_shorter_than_interval_has_start_and_end_only(self):
        cps = build_checkpoints(EQUATOR, 8, 600, DEPARTURE, 25)
        self.assertEqual([c["mile"] for c in cps], [0, 8])

    def test_mile_markers_scale_to_provider_distance(self):
        # Polyline measures ~69 mi but the provider says 80: markers follow the provider.
        cps = build_checkpoints(EQUATOR, 80, 4800, DEPARTURE, 10)
        self.assertEqual(cps[-1]["mile"], 80)
        self.assertEqual(len(cps), 9)
        self.assertAlmostEqual(cps[4]["lng"], 0.5, places=6)  # mile 40 is halfway

    def test_follows_a_bent_polyline(self):
        # East then north: halfway along the path is the corner.
        geometry = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]]
        cps = build_checkpoints(geometry, 138, 7200, DEPARTURE, 69)
        corner = cps[1]
        self.assertAlmostEqual(corner["lng"], 1.0, places=1)
        self.assertAlmostEqual(corner["lat"], 0.0, places=1)

    def test_values_are_monotonic_and_on_path(self):
        geometry = [[-87.6, 41.8], [-95.0, 40.0], [-104.9, 39.7]]
        cps = build_checkpoints(geometry, 1004.0, 54000, DEPARTURE, 10)
        miles = [c["mile"] for c in cps]
        etas = [c["eta"] for c in cps]
        self.assertEqual(miles, sorted(miles))
        self.assertEqual(etas, sorted(etas))
        self.assertEqual(miles[0], 0)
        self.assertEqual(miles[-1], 1004.0)
        for c in cps:
            self.assertTrue(39.7 - 1e-9 <= c["lat"] <= 41.8 + 1e-9)
            self.assertTrue(-104.9 - 1e-9 <= c["lng"] <= -87.6 + 1e-9)

    def test_repeated_vertices_do_not_break_interpolation(self):
        geometry = [[0.0, 0.0], [0.0, 0.0], [1.0, 0.0]]
        cps = build_checkpoints(geometry, 100, 6000, DEPARTURE, 50)
        self.assertEqual([c["mile"] for c in cps], [0, 50, 100])

    def test_zero_length_route_returns_only_the_start(self):
        cps = build_checkpoints([[5.0, 5.0], [5.0, 5.0]], 0, 0, DEPARTURE, 25)
        self.assertEqual(len(cps), 1)
        self.assertEqual(cps[0]["eta"], DEPARTURE)

    def test_preserves_timezone_awareness(self):
        cps = build_checkpoints(EQUATOR, 100, 6000, DEPARTURE, 25)
        self.assertEqual(cps[1]["eta"].utcoffset(), timedelta(0))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            build_checkpoints(EQUATOR, 100, 6000, DEPARTURE, 0)
        with self.assertRaises(ValueError):
            build_checkpoints([], 100, 6000, DEPARTURE, 25)
