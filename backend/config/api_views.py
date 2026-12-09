from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from pantry.models import PantryItem, Product
from recipes.models import Favorite, Recipe, RecipeSearch
from recipes.favorites import add_favorite, remove_favorite
from recipes.serializers import FavoriteSerializer, RecipeListSerializer

from .api_resources import (
    PantryItemResource, ProductResource, RecipeIngredientResource, RecipeResource,
    TagResource, mutate,
)


class ResourceViewSet(ModelViewSet):
    lookup_value_regex = r"[0-9]+"

    def perform_create(self, serializer):
        mutate(super().perform_create, serializer)

    def perform_update(self, serializer):
        mutate(super().perform_update, serializer)

    def perform_destroy(self, instance):
        mutate(super().perform_destroy, instance)


class ProductViewSet(ProductResource, ResourceViewSet):
    pass


class TagViewSet(TagResource, ResourceViewSet):
    pass


class RecipeIngredientViewSet(RecipeIngredientResource, ResourceViewSet):
    pass


class PantryItemViewSet(PantryItemResource, ResourceViewSet):
    pass


class RecipeViewSet(RecipeResource, ResourceViewSet):
    def get_queryset(self):
        if self.action == "list":
            return Recipe.objects.all()
        return super().get_queryset()

    def get_serializer_class(self):
        if self.action in {"list", "favorites"}:
            return RecipeListSerializer
        if self.action == "favorite":
            return FavoriteSerializer
        return super().get_serializer_class()

    @extend_schema(responses=RecipeListSerializer(many=True))
    @action(detail=False, methods=["get"])
    def favorites(self, request):
        recipes = Recipe.objects.filter(favorites__user=request.user)
        page = self.paginate_queryset(recipes)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(recipes, many=True).data)

    @extend_schema(methods=["POST"], request=None, responses={200: FavoriteSerializer, 201: FavoriteSerializer})
    @extend_schema(methods=["DELETE"], request=None, responses={204: None})
    @action(detail=True, methods=["post", "delete"], permission_classes=[IsAuthenticated])
    def favorite(self, request, pk=None):
        recipe = self.get_object()
        if request.method == "DELETE":
            mutate(remove_favorite, user=request.user, recipe=recipe)
            return Response(status=status.HTTP_204_NO_CONTENT)
        favorite, created = mutate(add_favorite, user=request.user, recipe=recipe)
        return Response(
            self.get_serializer(favorite).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class SummaryAPIView(APIView):
    @extend_schema(responses=inline_serializer(
        name="Summary",
        fields={
            "products": serializers.IntegerField(min_value=0),
            "recipes": serializers.IntegerField(min_value=0),
            "pantry_items": serializers.IntegerField(min_value=0),
            "favorite_recipes": serializers.IntegerField(min_value=0),
            "recipe_searches": serializers.IntegerField(min_value=0),
        },
    ))
    def get(self, request):
        user = request.user
        return Response({
            "products": Product.objects.count(),
            "recipes": Recipe.objects.count(),
            "pantry_items": PantryItem.objects.filter(user=user).count(),
            "favorite_recipes": Favorite.objects.filter(user=user).count(),
            "recipe_searches": RecipeSearch.objects.filter(user=user).count(),
        })
