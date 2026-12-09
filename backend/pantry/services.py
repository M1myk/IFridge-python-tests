from django.contrib.auth import get_user_model
from django.db import transaction

from .models import PantryItem


@transaction.atomic
def add_item(*, user, product, quantity):
    # Blokada właściciela zabezpiecza również równoczesne pierwsze dodanie produktu.
    get_user_model().objects.select_for_update().get(pk=user.pk)
    item = PantryItem.objects.filter(user=user, product=product).first()
    if item is None:
        item = PantryItem(user=user, product=product, quantity=quantity)
    else:
        item.quantity += quantity
    item.unit = product.default_unit
    item.save()
    return item
