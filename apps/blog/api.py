import logging

from django.core.cache import cache
from django.db.models import Count, Q, QuerySet
from django.shortcuts import get_object_or_404
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import (
    AllowAny,
    BasePermission,
    IsAuthenticated,
)
from rest_framework.request import Request
from rest_framework.response import Response

from apps.api_mixins import ValidationMixin
from settings.api_constants import (
    CACHE_TIMEOUT,
    CATEGORIES_KEY,
    PAGE_SIZE,
    TAGS_KEY,
)

from .models import Category, Comment, Post, Tag
from .permissions import PostPermission
from .serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from .tasks import send_new_comment_email

logger = logging.getLogger(__name__)


class CachedListViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        try:
            data = cache.get(self.cache_key)
        except RedisError:
            data = None
        if data is None:
            queryset = self.model.objects.order_by("name")
            data = list(self.serializer_class(queryset, many=True).data)
            try:
                cache.set(self.cache_key, data, CACHE_TIMEOUT)
            except RedisError:
                logger.warning("Redis cache unavailable")
        return Response(data)


class CategoryViewSet(CachedListViewSet):
    model = Category
    serializer_class = CategorySerializer
    cache_key = CATEGORIES_KEY


class TagViewSet(CachedListViewSet):
    model = Tag
    serializer_class = TagSerializer
    cache_key = TAGS_KEY


class PostPagination(PageNumberPagination):
    page_size = PAGE_SIZE


class PostLookMixin:
    def queryset(self) -> QuerySet[Post]:
        return (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .annotate(comments_count=Count("comments", distinct=True))
        )

    def get_post(self, pk: str | None, published_only: bool = False) -> Post:
        visible = Q(status=Post.Status.PUBLISHED)
        if not published_only and self.request.user.is_authenticated:
            visible |= Q(author=self.request.user)
        return get_object_or_404(self.queryset().filter(visible), pk=pk)


class PostViewSet(ValidationMixin, PostLookMixin, viewsets.ViewSet):
    lookup_value_regex = r"[0-9]{1,18}"

    def get_permissions(self) -> list[BasePermission]:
        public = self.action in ("list", "retrieve") or (
            self.action == "comments" and self.request.method == "GET"
        )
        if public:
            return [AllowAny()]
        return [IsAuthenticated(), PostPermission()]

    def list(self, request: Request) -> Response:
        posts = (
            self.queryset()
            .filter(status=Post.Status.PUBLISHED)
            .order_by("-created_at", "-pk")
        )
        category = request.query_params.get("category")
        if category is not None:
            posts = posts.filter(category__slug=category)
        paginator = PostPagination()
        page = paginator.paginate_queryset(posts, request, view=self)
        serializer = PostListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        return Response(PostDetailSerializer(self.get_post(pk)).data)

    def create(self, request: Request) -> Response:
        serializer = self.validate_serializer(
            PostWriteSerializer(data=request.data)
        )
        post = serializer.save(author=request.user)
        return Response(
            PostDetailSerializer(self.queryset().get(pk=post.pk)).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(
        self, request: Request, pk: str | None = None
    ) -> Response:
        post = self.get_post(pk)
        self.check_object_permissions(request, post)
        serializer = self.validate_serializer(
            PostWriteSerializer(post, data=request.data, partial=True)
        )
        serializer.save()
        return Response(
            PostDetailSerializer(self.queryset().get(pk=post.pk)).data
        )

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        post = self.get_post(pk)
        self.check_object_permissions(request, post)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="comments")
    def comments(self, request: Request, pk: str | None = None) -> Response:
        post = self.get_post(pk, published_only=True)
        if request.method == "GET":
            comments = (
                Comment.objects.filter(post=post)
                .select_related("author")
                .order_by("created_at", "pk")
            )
            return Response(CommentSerializer(comments, many=True).data)
        serializer = self.validate_serializer(
            CommentSerializer(data=request.data)
        )
        comment = serializer.save(post=post, author=request.user)
        if post.author_id != request.user.pk:
            try:
                send_new_comment_email.delay(comment.pk)
            except (OperationalError, RedisError):
                logger.exception("Could not queue comment email")
        return Response(serializer.data, status=status.HTTP_201_CREATED)
