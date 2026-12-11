from unittest import mock

from django.test import SimpleTestCase, override_settings
from rest_framework.test import APISimpleTestCase

from . import mapbox


def fake_response(payload, status=200):
    response = mock.Mock()
    response.status_code = status
    response.json.return_value = payload
    return response


GEOCODE_OK = {
    "features": [
        {
            "geometry": {"coordinates": [-87.62, 41.88]},
            "properties": {"full_address": "Chicago, Illinois, United States"},
        }
    ]
}


def directions(n):
    return {
        "code": "Ok",
        "routes": [
            {
                "distance": 160934.4 * (i + 1),
                "duration": 3600 * (i + 1),
                "geometry": {"coordinates": [[-87.6, 41.8], [-87.5, 41.9]]},
                "legs": [{"summary": f"I-{90 + i}"}],
            }
            for i in range(n)
        ],
    }


@override_settings(MAPBOX_TOKEN="test-token")
class MapboxClientTests(SimpleTestCase):
    @mock.patch("routing.mapbox.requests.get")
    def test_geocode_parses_first_feature(self, get):
        get.return_value = fake_response(GEOCODE_OK)
        place = mapbox.geocode("Chicago")
        self.assertEqual(place, {"name": "Chicago, Illinois, United States", "lat": 41.88, "lng": -87.62})

    @mock.patch("routing.mapbox.requests.get")
    def test_geocode_no_match_raises(self, get):
        get.return_value = fake_response({"features": []})
        with self.assertRaises(mapbox.LocationNotFound):
            mapbox.geocode("zzzz")

    @mock.patch("routing.mapbox.requests.get")
    def test_routes_are_parsed_and_capped_at_three(self, get):
        get.return_value = fake_response(directions(4))
        routes = mapbox.get_routes({"lat": 1, "lng": 2}, {"lat": 3, "lng": 4})
        self.assertEqual(len(routes), 3)
        self.assertEqual(routes[0]["id"], "route-1")
        self.assertEqual(routes[0]["distance_miles"], 100.0)
        self.assertEqual(routes[1]["duration_seconds"], 7200)
        self.assertEqual(routes[0]["summary"], "I-90")

    @mock.patch("routing.mapbox.requests.get")
    def test_no_route_raises(self, get):
        get.return_value = fake_response({"code": "NoRoute", "routes": []})
        with self.assertRaises(mapbox.RouteNotFound):
            mapbox.get_routes({"lat": 1, "lng": 2}, {"lat": 3, "lng": 4})

    @mock.patch("routing.mapbox.requests.get")
    def test_upstream_http_error_is_a_provider_error(self, get):
        get.return_value = fake_response({}, status=429)
        with self.assertRaises(mapbox.ProviderError):
            mapbox.geocode("Chicago")

    @override_settings(MAPBOX_TOKEN="")
    def test_missing_token_is_reported(self):
        with self.assertRaises(mapbox.ProviderError) as ctx:
            mapbox.geocode("Chicago")
        self.assertEqual(ctx.exception.status, 500)


VALID_PAYLOAD = {
    "origin": "Chicago, IL",
    "destination": "Denver, CO",
    "departure_time": "2026-12-10T14:00:00Z",
    "load_weight_lbs": 38000,
}

ROUTE = {
    "id": "route-1",
    "summary": "I-80",
    "distance_miles": 100.0,
    "duration_seconds": 6000,
    "geometry": [[0.0, 0.0], [1.0, 0.0]],
}


class RoutesViewTests(APISimpleTestCase):
    def test_rejects_invalid_payload(self):
        response = self.client.post("/api/routes/", {**VALID_PAYLOAD, "load_weight_lbs": 0}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("load_weight_lbs", response.json())

    def test_requires_all_fields(self):
        response = self.client.post("/api/routes/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), set(VALID_PAYLOAD))

    @mock.patch("routing.views.mapbox.get_routes")
    @mock.patch("routing.views.mapbox.geocode")
    def test_returns_routes(self, geocode, get_routes):
        geocode.return_value = {"name": "X", "lat": 1.0, "lng": 2.0}
        get_routes.return_value = [ROUTE]
        response = self.client.post("/api/routes/", VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["load_weight_lbs"], 38000)
        self.assertEqual(body["checkpoint_interval_miles"], 25)  # default
        checkpoints = body["routes"][0]["checkpoints"]
        self.assertEqual([c["mile"] for c in checkpoints], [0, 25, 50, 75, 100])
        self.assertEqual(checkpoints[0]["eta"], "2026-12-10T14:00:00+00:00")
        self.assertEqual(checkpoints[-1]["eta"], "2026-12-10T15:40:00+00:00")

    @mock.patch("routing.views.mapbox.get_routes")
    @mock.patch("routing.views.mapbox.geocode")
    def test_honours_checkpoint_interval(self, geocode, get_routes):
        geocode.return_value = {"name": "X", "lat": 1.0, "lng": 2.0}
        get_routes.return_value = [ROUTE]
        payload = {**VALID_PAYLOAD, "checkpoint_interval_miles": 50}
        body = self.client.post("/api/routes/", payload, format="json").json()
        self.assertEqual([c["mile"] for c in body["routes"][0]["checkpoints"]], [0, 50, 100])

    def test_rejects_unsupported_interval(self):
        payload = {**VALID_PAYLOAD, "checkpoint_interval_miles": 15}
        response = self.client.post("/api/routes/", payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("checkpoint_interval_miles", response.json())

    @mock.patch("routing.views.mapbox.geocode", side_effect=mapbox.LocationNotFound("Nowhere"))
    def test_provider_errors_map_to_their_status(self, _geocode):
        response = self.client.post("/api/routes/", VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, 422)
        self.assertIn("Nowhere", response.json()["error"])

    def test_health(self):
        self.assertEqual(self.client.get("/api/health/").json(), {"status": "ok"})
