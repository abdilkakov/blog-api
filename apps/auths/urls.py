from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import HeaderTokenRefreshView, UserViewSet

router = SimpleRouter(trailing_slash=False)
router.register("users", UserViewSet, basename="users")
urlpatterns = router.urls + [
    path("token/refresh", HeaderTokenRefreshView.as_view())
]
