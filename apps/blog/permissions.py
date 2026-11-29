from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView


class PostPermission(BasePermission):
    def has_object_permission(
        self, request: Request, view: APIView, obj: Any
    ) -> bool:
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE":
            return obj.author_id == request.user.pk or request.user.is_staff
        return obj.author_id == request.user.pk
