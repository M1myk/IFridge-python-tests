from django.contrib import admin

from .models import Favorite, Recipe, RecipeIngredient, RecipeSearch, SearchResult, Tag


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 0
    autocomplete_fields = ("product",)
    readonly_fields = ("is_pantry_staple",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = (
        "title", "category", "total_time_minutes", "servings", "created_at"
    )
    list_filter = ("category", "created_at", "tags")
    filter_horizontal = ("tags",)
    search_fields = ("title", "description")
    readonly_fields = ("created_at", "updated_at")
    inlines = (RecipeIngredientInline,)


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = (
        "name", "recipe", "product", "quantity", "unit", "is_optional"
    )
    search_fields = ("name", "recipe__title")
    list_filter = ("is_optional",)
    autocomplete_fields = ("recipe", "product")
    readonly_fields = ("is_pantry_staple",)


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "recipe", "created_at")
    search_fields = ("user__username", "recipe__title")
    autocomplete_fields = ("user", "recipe")


class SearchResultInline(admin.TabularInline):
    model = SearchResult
    extra = 0
    autocomplete_fields = ("recipe",)


@admin.register(RecipeSearch)
class RecipeSearchAdmin(admin.ModelAdmin):
    list_display = (
        "id", "user", "prompt_version", "schema_version",
        "created_at", "expires_at",
    )
    list_filter = ("created_at", "expires_at")
    search_fields = ("user__username", "fingerprint")
    autocomplete_fields = ("user",)
    readonly_fields = ("created_at",)
    inlines = (SearchResultInline,)


@admin.register(SearchResult)
class SearchResultAdmin(admin.ModelAdmin):
    list_display = ("search", "recipe", "rank", "match_status")
    list_filter = ("match_status",)
    search_fields = ("recipe__title", "search__user__username")
    autocomplete_fields = ("search", "recipe")
