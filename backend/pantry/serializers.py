from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import PantryItem, Product


class ProductSerializer(serializers.Serializer):

    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=120)
    default_unit = serializers.ChoiceField(choices=Product.Unit.choices)
    is_pantry_staple = serializers.BooleanField(read_only=True)
    aliases = serializers.ListField(
        child=serializers.CharField(max_length=120), required=False,
    )
    created_at = serializers.DateTimeField(read_only=True)

    def validate_name(self, value):
        return " ".join(value.split())

    def validate(self, attrs):
        # Sprawdzamy także ograniczenia modelu, np. unikalność nazwy
        # niezależnie od wielkości liter. Kopia nie zmienia instance przy is_valid().
        candidate = Product()
        if self.instance is not None:
            for field in Product._meta.concrete_fields:
                setattr(candidate, field.attname, getattr(self.instance, field.attname))
            candidate._state.adding = False
            candidate._state.db = self.instance._state.db
        for name, value in attrs.items():
            setattr(candidate, name, value)
        try:
            candidate.full_clean()
        except DjangoValidationError as error:
            errors = error.message_dict
            if "__all__" in errors:
                errors["non_field_errors"] = errors.pop("__all__")
            raise serializers.ValidationError(errors) from error
        return attrs

    def create(self, validated_data):
        return Product.objects.create(**validated_data)

    def update(self, instance, validated_data):
        for name, value in validated_data.items():
            setattr(instance, name, value)
        instance.save()
        return instance


class ProductModelSerializer(ProductSerializer, serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ("id", "name", "default_unit", "is_pantry_staple", "aliases", "created_at")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance and attrs.get("default_unit", self.instance.default_unit) != self.instance.default_unit:
            if self.instance.pantry_items.exists() or self.instance.recipe_ingredients.exists():
                raise serializers.ValidationError({"default_unit": "Jednostka jest używana w zapasach lub przepisach."})
        return attrs


class PantryItemSerializer(serializers.ModelSerializer):
    product = ProductModelSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(source="product", queryset=Product.objects.all())
    unit = serializers.ReadOnlyField()
    owner = serializers.ReadOnlyField(source="user.username")

    class Meta:

        model = PantryItem
        fields = ("id", "owner", "product", "product_id", "quantity", "unit", "updated_at")

    def validate(self, attrs):

        product = attrs.get("product", self.instance.product if self.instance else None)
        if PantryItem.objects.filter(user=self.context["request"].user, product=product).exclude(
            pk=self.instance.pk if self.instance else None
        ).exists():
            raise serializers.ValidationError({"product_id": "Ten produkt jest już w Twojej lodówce."})
        return attrs

    def create(self, validated_data):
        validated_data["unit"] = validated_data["product"].default_unit
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data["unit"] = validated_data.get("product", instance.product).default_unit
        return super().update(instance, validated_data)
