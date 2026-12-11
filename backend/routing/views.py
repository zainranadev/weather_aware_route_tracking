from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView

from . import mapbox
from .checkpoints import build_checkpoints
from .serializers import RouteRequestSerializer


@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


def _with_checkpoints(route: dict, departure, interval: int) -> dict:
    checkpoints = build_checkpoints(
        route["geometry"],
        route["distance_miles"],
        route["duration_seconds"],
        departure,
        interval,
    )
    for checkpoint in checkpoints:
        checkpoint["eta"] = checkpoint["eta"].isoformat()
    return {**route, "checkpoints": checkpoints}


class RoutesView(APIView):
    """POST /api/routes/ -> up to 3 route options, each with ETA-stamped checkpoints."""

    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            origin = mapbox.geocode(data["origin"])
            destination = mapbox.geocode(data["destination"])
            routes = mapbox.get_routes(origin, destination)
        except mapbox.ProviderError as exc:
            return Response({"error": str(exc)}, status=exc.status)

        interval = data["checkpoint_interval_miles"]
        return Response(
            {
                "origin": origin,
                "destination": destination,
                "departure_time": data["departure_time"].isoformat(),
                "load_weight_lbs": data["load_weight_lbs"],
                "checkpoint_interval_miles": interval,
                "routes": [_with_checkpoints(r, data["departure_time"], interval) for r in routes],
            }
        )
