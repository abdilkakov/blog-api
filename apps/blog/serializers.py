from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils.text import slugify
from rest_framework import serializers

from .models import Category, Comment, Post, Tag

SLUG_RETRIES = 10


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ("id", "first_name", "last_name")


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug")


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("id", "name", "slug")


class PostListSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = (
            "id",
            "title",
            "slug",
            "author",
            "category",
            "tags",
            "comments_count",
            "created_at",
        )


class PostDetailSerializer(PostListSerializer):
    class Meta(PostListSerializer.Meta):
        fields = PostListSerializer.Meta.fields + ("body", "updated_at")


class PostWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = ("title", "body", "category", "tags", "status")

        def create(self, validated_data: dict) -> Post:
            limit = Post._meta.get_field("slug").max_length
            base = slugify(validated_data["title"]) or "post"
            slug = base[:limit]
            number = 2
            while Post.objects.filter(slug=slug).exists():
                suffix = f"-{number}"
                slug = base[: limit - len(suffix)] + suffix
                number += 1
            for attempt in range(SLUG_RETRIES):
                try:
                    with transaction.atomic():
                        return super().create({**validated_data, "slug": slug})
                except IntegrityError as exc:
                    if not Post.objects.filter(slug=slug).exists():
                        raise serializers.ValidationError(
                            "Could not create post."
                        ) from exc
                    suffix = f"-{number}"
                    slug = base[: limit - len(suffix)] + suffix
                    number += 1
            raise serializers.ValidationError(
                "Could not allocate a unique slug."
            )


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "author", "body", "created_at")
        read_only_fields = ("id", "author", "created_at")
        extra_kwargs = {"body": {"allow_blank": False}}
