from rest_framework import serializers
from datetime import datetime, date


class TaskInputSerializer(serializers.Serializer):
    """
    Validates a task object received from the API.
    We don't require 'id' but support it if provided.
    """
    id = serializers.CharField(required=False)  # external ID
    title = serializers.CharField(max_length=255)
    due_date = serializers.DateField(required=False, allow_null=True)
    estimated_hours = serializers.FloatField()
    importance = serializers.IntegerField(min_value=1, max_value=10)
    dependencies = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_empty=True
    )

    def validate_due_date(self, value):
        # Allow past dates, just return
        return value

    def validate_estimated_hours(self, value):
        if value <= 0:
            raise serializers.ValidationError("estimated_hours must be > 0")
        return value
