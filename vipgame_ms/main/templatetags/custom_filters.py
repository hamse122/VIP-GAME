from django import template
from ..models import FoodItem  # Import your FoodItem model

register = template.Library()

@register.filter
def filter_by_category(items, category):
    # Assuming items is a queryset of FoodItems
    return items.filter(category=category)

@register.filter
def get_item(order_items, item_id):
    # order_items is a dictionary from the view {item_id: quantity}
    return order_items.get(item_id, 0)