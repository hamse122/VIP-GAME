from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model
from .models import (
    TVChannel, TVSchedule, Booking, 
    FoodCategory, FoodItem, FoodOrder, 
    OrderItem, Notification
)
from django.utils.html import format_html

User = get_user_model()

# Unregister the default User admin if already registered
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'phone', 'profile_picture_display')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone')
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'profile_picture', 'phone')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'first_name', 'last_name', 'phone'),
        }),
    )
    
    def profile_picture_display(self, obj):
        if obj.profile_picture:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover; border-radius: 50%;" />', obj.profile_picture.url)
        return "-"
    profile_picture_display.short_description = 'Profile Picture'

@admin.register(TVChannel)
class TVChannelAdmin(admin.ModelAdmin):
    list_display = ('name', 'channel_number')
    search_fields = ('name', 'channel_number')
    ordering = ('channel_number',)

@admin.register(TVSchedule)
class TVScheduleAdmin(admin.ModelAdmin):
    list_display = ('tv_channel', 'date', 'start_time', 'end_time', 'status', 'amount', 'duration', 'created_by')
    list_filter = ('status', 'tv_channel', 'date')
    search_fields = ('tv_channel__name', 'created_by__username')
    date_hierarchy = 'date'
    ordering = ('-date', 'start_time')
    
    def duration(self, obj):
        return obj.duration
    duration.short_description = 'Duration'

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'phone', 'ps_type', 'date', 'time', 'created_by', 'created_at')
    list_filter = ('ps_type', 'date', 'created_by')
    search_fields = ('customer_name', 'phone')
    date_hierarchy = 'date'
    ordering = ('-date', '-time')
    # Make created_by not required in admin
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields['created_by'].required = False
        return form

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ('price',)
    fields = ('food_item', 'quantity', 'price')
    autocomplete_fields = ['food_item']

@admin.register(FoodOrder)
class FoodOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_name', 'phone', 'total_amount', 'status', 'created_at', 'created_by')
    list_filter = ('status', 'created_at')
    search_fields = ('customer_name', 'phone', 'created_by__username')
    inlines = [OrderItemInline]
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    actions = ['mark_as_completed']
    
    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed')
    mark_as_completed.short_description = "Mark selected orders as completed"

@admin.register(FoodCategory)
class FoodCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'item_count', 'created_at')
    search_fields = ('name', 'description')
    
    def item_count(self, obj):
        return obj.fooditem_set.count()
    item_count.short_description = 'Items'

@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_available', 'image_display')
    list_filter = ('category', 'is_available')
    search_fields = ('name', 'description')
    list_editable = ('price', 'is_available')
    prepopulated_fields = {'description': ('name',)}
    
    def image_display(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "-"
    image_display.short_description = 'Image'

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message_preview', 'is_read', 'created_at', 'related_url')
    list_filter = ('is_read', 'created_at')
    search_fields = ('user__username', 'message')
    list_editable = ('is_read',)
    date_hierarchy = 'created_at'
    
    def message_preview(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_preview.short_description = 'Message'