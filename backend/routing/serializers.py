from rest_framework import serializers

from .checkpoints import ALLOWED_INTERVALS

MAX_LOAD_LBS = 80_000  # US federal gross vehicle weight limit
DEFAULT_INTERVAL_MILES = 25


class RouteRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=200)
    destination = serializers.CharField(max_length=200)
    departure_time = serializers.DateTimeField()
    load_weight_lbs = serializers.IntegerField(min_value=1, max_value=MAX_LOAD_LBS)
    checkpoint_interval_miles = serializers.ChoiceField(
        choices=ALLOWED_INTERVALS, default=DEFAULT_INTERVAL_MILES
    )
