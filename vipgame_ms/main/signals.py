from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import TVChannel, FoodCategory, FoodItem

User = get_user_model()

@receiver(post_save, sender=User)
def create_default_data(sender, instance, created, **kwargs):
    if created and User.objects.count() == 1:
        # Create default TV channels
        TVChannel.objects.bulk_create([
            TVChannel(name="Ps5", channel_number=1),
            TVChannel(name="Ps4", channel_number=2),
            TVChannel(name="Ps5", channel_number=3),
            TVChannel(name="Ps5", channel_number=4),
            TVChannel(name="Ps4", channel_number=5),
            TVChannel(name="Ps4", channel_number=6),
        ])
        
        # Create default food categories and items
        main_course = FoodCategory.objects.create(name="Main Course")
        drinks = FoodCategory.objects.create(name="Drinks")
        
        FoodItem.objects.bulk_create([
            FoodItem(category=main_course, name="Shawarma Chicken", price=5.99, description="Delicious chicken shawarma"),
            FoodItem(category=main_course, name="Chicken Rice", price=6.99, description="Chicken with fragrant rice"),
            FoodItem(category=main_course, name="Burger", price=4.99, description="Classic beef burger"),
            FoodItem(category=main_course, name="Sandwich", price=3.99, description="Fresh sandwich"),
            FoodItem(category=drinks, name="Strawberry", price=1.99, description="Strawberry flavored drink"),
            FoodItem(category=drinks, name="Mango", price=1.99, description="Mango flavored drink"),
            FoodItem(category=drinks, name="Milk & Banana", price=2.49, description="Healthy banana milk"),
        ])