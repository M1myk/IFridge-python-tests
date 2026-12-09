from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import BasePermission, SAFE_METHODS

from pantry.models import PantryItem, Product
from pantry.serializers import PantryItemSerializer, ProductModelSerializer
from recipes.models import Recipe, RecipeIngredient, Tag
from recipes.serializers import RecipeIngredientSerializer, RecipeSerializer, TagSerializer


class CatalogAccess(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user.is_authenticated
            and (request.method in SAFE_METHODS or request.user.is_staff)
        )


class Conflict(APIException):
    status_code = 409
    default_detail = "Operacja koliduje z zapisanymi danymi lub ich powiązaniami."


def mutate(operation, *args, **kwargs):
    try:
        with transaction.atomic():
            return operation(*args, **kwargs)
    except DjangoValidationError as error:
        detail = error.message_dict if hasattr(error, "error_dict") else error.messages
        raise ValidationError(detail) from error
    except IntegrityError as error:
        raise Conflict() from error


class ProductResource:
    queryset = Product.objects.all()
    serializer_class = ProductModelSerializer
    permission_classes = [CatalogAccess]


class TagResource:
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [CatalogAccess]


class RecipeResource:
    queryset = Recipe.objects.prefetch_related("ingredients__product", "tags")
    serializer_class = RecipeSerializer
    permission_classes = [CatalogAccess]


class RecipeIngredientResource:
    queryset = RecipeIngredient.objects.select_related("product", "recipe").order_by("pk")
    serializer_class = RecipeIngredientSerializer
    permission_classes = [CatalogAccess]


class PantryItemResource:
    queryset = PantryItem.objects.select_related("product", "user")
    serializer_class = PantryItemSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset.none()
        return self.queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        mutate(serializer.save, user=self.request.user)
