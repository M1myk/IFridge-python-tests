from django.contrib import admin

from .models import PantryItem, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "default_unit", "is_pantry_staple", "created_at")
    list_filter = ("default_unit", "is_pantry_staple")
    list_editable = ("is_pantry_staple",)
    search_fields = ("name",)
    readonly_fields = ("created_at",)


@admin.register(PantryItem)
class PantryItemAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "quantity", "unit", "updated_at")
    list_filter = ("unit", "updated_at")
    search_fields = ("user__username", "product__name")
    autocomplete_fields = ("user", "product")
    readonly_fields = ("updated_at",)
