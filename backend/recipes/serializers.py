import hashlib
import json

from django.db import transaction
from rest_framework import serializers

from pantry.models import Product
from pantry.serializers import ProductModelSerializer
from users.serializers import UserSerializer

from .models import Favorite, Recipe, RecipeIngredient, RecipeSearch, SearchResult, Tag


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("id", "name")


class IngredientDataSerializer(serializers.ModelSerializer):
    product = ProductModelSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        source="product", queryset=Product.objects.all(), required=False, allow_null=True,
    )
    is_pantry_staple = serializers.ReadOnlyField(source="product.is_pantry_staple", default=False)

    class Meta:
        model = RecipeIngredient
        fields = ("id", "product", "product_id", "name", "quantity", "unit", "is_optional", "is_pantry_staple")

    def validate(self, attrs):
        def value(name, default=None):
            return attrs.get(name, getattr(self.instance, name, default))

        quantity = value("quantity")
        if quantity is None and not value("is_optional", False):
            raise serializers.ValidationError({"quantity": "Podaj ilość wymaganego składnika."})
        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError({"quantity": "Ilość musi być większa od zera."})
        product = value("product")
        if product and value("unit") != product.default_unit:
            raise serializers.ValidationError({"unit": "Jednostka musi być zgodna z katalogiem."})
        return attrs


class RecipeIngredientSerializer(IngredientDataSerializer):
    class Meta(IngredientDataSerializer.Meta):
        fields = (*IngredientDataSerializer.Meta.fields, "recipe")


class RecipeListSerializer(serializers.ModelSerializer):
    category_label = serializers.ReadOnlyField(source="get_category_display")

    class Meta:
        model = Recipe
        fields = ("id", "title", "category", "category_label", "total_time_minutes", "servings")


class RecipeStepSerializer(serializers.Serializer):
    step = serializers.IntegerField(min_value=1)
    text = serializers.CharField(max_length=2000)


class RecipeSerializer(RecipeListSerializer):
    instructions = serializers.JSONField()
    ingredients = IngredientDataSerializer(many=True)
    tags = TagSerializer(many=True, read_only=True)
    tag_ids = serializers.PrimaryKeyRelatedField(
        source="tags", queryset=Tag.objects.all(), many=True, write_only=True, required=False,
    )
    ingredient_count = serializers.SerializerMethodField()
    optional_ingredient_count = serializers.SerializerMethodField()

    class Meta(RecipeListSerializer.Meta):
        fields = (
            *RecipeListSerializer.Meta.fields, "description", "instructions", "ingredients",
            "ingredient_count", "optional_ingredient_count", "tags", "tag_ids",
            "content_hash", "created_at", "updated_at",
        )
        read_only_fields = ("content_hash",)

    def get_ingredient_count(self, obj) -> int:
        return len(obj.ingredients.all())

    def get_optional_ingredient_count(self, obj) -> int:
        return sum(item.is_optional for item in obj.ingredients.all())

    def validate_instructions(self, value):
        if not isinstance(value, list) or not value:
            raise serializers.ValidationError("Podaj przynajmniej jeden krok przygotowania.")
        steps = RecipeStepSerializer(data=value, many=True)
        steps.is_valid(raise_exception=True)
        if [step["step"] for step in steps.validated_data] != list(range(1, len(value) + 1)):
            raise serializers.ValidationError("Numeruj kroki kolejno od 1.")
        texts = [" ".join(step["text"].casefold().split()) for step in steps.validated_data]
        if len(set(texts)) != len(texts):
            raise serializers.ValidationError("Kroki przygotowania nie mogą się powtarzać.")
        return steps.validated_data

    def validate_tag_ids(self, value):
        if len(set(value)) != len(value):
            raise serializers.ValidationError("Każdy tag można podać tylko raz.")
        return value

    def validate(self, attrs):
        ingredients = attrs.get("ingredients")
        if ingredients is not None and not any(not item.get("is_optional", False) for item in ingredients):
            raise serializers.ValidationError({"ingredients": "Podaj przynajmniej jeden wymagany składnik."})
        for index, ingredient in enumerate(ingredients or []):
            # Przy PATCH cała podana lista zastępuje składniki, więc wiersze muszą być kompletne.
            if not {"name", "unit"} <= ingredient.keys():
                raise serializers.ValidationError({"ingredients": f"Składnik {index + 1} wymaga nazwy i jednostki."})
        if self.instance is None and not attrs.get("instructions"):
            raise serializers.ValidationError({"instructions": "Podaj kroki przygotowania."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        ingredients = validated_data.pop("ingredients")
        tags = validated_data.pop("tags", [])
        content = json.dumps(
            {**validated_data, "ingredients": ingredients}, sort_keys=True,
            ensure_ascii=False, default=lambda value: value.pk if isinstance(value, Product) else str(value),
        )
        recipe = Recipe.objects.create(
            **validated_data, content_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
        )
        for item in ingredients:
            RecipeIngredient.objects.create(recipe=recipe, **item)
        recipe.tags.set(tags)
        return recipe

    @transaction.atomic
    def update(self, instance, validated_data):
        ingredients = validated_data.pop("ingredients", None)
        recipe = super().update(instance, validated_data)
        if ingredients is not None:
            recipe.ingredients.all().delete()
            for item in ingredients:
                RecipeIngredient.objects.create(recipe=recipe, **item)
            if hasattr(recipe, "_prefetched_objects_cache"):
                recipe._prefetched_objects_cache.pop("ingredients", None)
        return recipe


class FavoriteSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    recipe = RecipeListSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ("id", "user", "recipe", "created_at")
        read_only_fields = fields


class SearchResultSerializer(serializers.ModelSerializer):
    recipe = RecipeListSerializer(read_only=True)

    class Meta:
        model = SearchResult
        fields = ("id", "search", "recipe", "rank", "missing_ingredients", "match_status")
        read_only_fields = fields


class RecipeSearchSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    results = SearchResultSerializer(many=True, read_only=True)

    class Meta:
        model = RecipeSearch
        fields = (
            "id", "user", "fingerprint", "filters", "pantry_snapshot", "prompt_version",
            "schema_version", "created_at", "expires_at", "results",
        )
        read_only_fields = fields
