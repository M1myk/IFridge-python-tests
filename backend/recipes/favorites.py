from .models import Favorite


def add_favorite(*, user, recipe):
    return Favorite.objects.get_or_create(user=user, recipe=recipe)


def remove_favorite(*, user, recipe):
    return Favorite.objects.filter(user=user, recipe=recipe).delete()
