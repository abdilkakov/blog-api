from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.api_mixins import ValidationMixin
from settings.api_constants import ACCESS_HEADER, REFRESH_HEADER

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer


class UserViewSet(ValidationMixin, viewsets.ViewSet):
    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def register(self, request: Request) -> Response:
        serializer = self.validate_serializer(
            RegisterSerializer(data=request.data)
        )
        user = serializer.save()
        return Response(
            UserSerializer(user).data, status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def login(self, request: Request) -> Response:
        serializer = self.validate_serializer(
            LoginSerializer(data=request.data)
        )
        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        return Response(
            UserSerializer(user).data,
            headers={
                ACCESS_HEADER: str(refresh.access_token),
                REFRESH_HEADER: str(refresh),
            },
        )

    @action(detail=False, methods=["get", "patch"])
    def me(self, request: Request) -> Response:
        if request.method == "PATCH":
            serializer = self.validate_serializer(
                UserSerializer(request.user, data=request.data, partial=True)
            )
            serializer.save()
            return Response(serializer.data)
        return Response(UserSerializer(request.user).data)


class HeaderTokenRefreshView(TokenRefreshView):
    def post(
        self, request: Request, *args: object, **kwargs: object
    ) -> Response:
        response = super().post(request, *args, **kwargs)
        if response.status_code == status.HTTP_200_OK:
            response[ACCESS_HEADER] = response.data.pop("access")
            response.data.pop("refresh", None)
        return response
