from typing import TypeVar

from rest_framework.serializers import BaseSerializer

SerializerType = TypeVar("SerializerType", bound=BaseSerializer)


class ValidationMixin:
    @staticmethod
    def validate_serializer(serializer: SerializerType) -> SerializerType:
        serializer.is_valid(raise_exception=True)
        return serializer
