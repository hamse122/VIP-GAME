from django.urls import path
from . import views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),

    # Auth URLs
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Profile URLs
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),
    path('profile/change-password/', views.change_password_view, name='change_password'),

    # Dashboard
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # TV Schedule
    path('tv-schedule/', views.tv_schedule_list_view, name='tv_schedule_list'),
    path('tv-schedule/add/', views.add_tv_schedule_view, name='add_tv_schedule'),
    path('tv-schedule/<int:pk>/edit/', views.edit_tv_schedule_view, name='edit_tv_schedule'),
    path('tv-schedule/<int:pk>/delete/', views.delete_tv_schedule_view, name='delete_tv_schedule'),
    path('tv-schedule/<int:pk>/receipt/', views.tv_schedule_receipt_view, name='tv_schedule_receipt'),

    # Booking
    path('booking/', views.booking_list_view, name='booking_list'),
    path('booking/add/', views.add_booking_view, name='add_booking'),
    path('booking/<int:pk>/edit/', views.edit_booking_view, name='edit_booking'),
    path('booking/<int:pk>/delete/', views.delete_booking_view, name='delete_booking'),

    # Food Order
    path('food/menu/', views.food_menu_view, name='food_menu'),
    path('food/order/', views.food_order_list_view, name='food_order_list'),
    path('food/order/add/', views.create_food_order_view, name='create_food_order'),
    path('food/order/<int:pk>/edit/', views.edit_food_order_view, name='edit_food_order'),
    path('food/order/<int:pk>/delete/', views.delete_food_order_view, name='delete_food_order'),
    path('food/order/<int:pk>/receipt/', views.food_order_receipt_view, name='food_order_receipt'),

    # Reports
    path('reports/tv/', views.tv_report_view, name='tv_report'),
    path('reports/food-sales/', views.food_sales_report_view, name='food_sales_report'),
    path('reports/tv/export/', views.export_tv_report_csv, name='export_tv_report'),
    path('reports/food-sales/export/', views.export_food_sales_report_csv, name='export_food_sales_report'),

    # AJAX
    path('notifications/', views.get_notifications, name='get_notifications'),
    path('notifications/<int:pk>/read/', views.mark_notification_read, name='mark_notification_read'),

    # POS Fast Food
    path('pos_dashboard/', views.pos_dashboard, name='pos_dashboard'),
    path('create-order/', views.create_order, name='create_order'),
    path('order/<int:pk>/', views.order_detail, name='order_detail'),
    path('order/<int:pk>/update-status/<str:status>/', views.update_order_status, name='update_order_status'),
    path('orders/', views.order_list, name='order_list'),
    path('manage-menu/', views.manage_menu, name='manage_menu'),
    path('add-category/', views.add_category, name='add_category'),
    path('add-food-item/', views.add_food_item, name='add_food_item'),
    path('edit-food-item/<int:pk>/', views.edit_food_item, name='edit_food_item'),
    path('sales-report/', views.sales_report, name='sales_report'),
    path('export-sales-report/', views.export_sales_report, name='export_sales_report'),

    # Inventory Management
    path('inventory/', views.inventory_dashboard, name='inventory_dashboard'),
    path('inventory/items/', views.inventory_list, name='inventory_list'),
    path('inventory/items/add/', views.add_inventory_item, name='add_inventory_item'),
    path('inventory/items/<int:pk>/', views.inventory_detail, name='inventory_detail'),
    path('inventory/items/edit/<int:pk>/', views.edit_inventory_item, name='edit_inventory_item'),
    
    # Inventory Categories
    path('inventory/categories/', views.category_list, name='category_list'),
    path('inventory/categories/add/', views.add_category, name='add_category'),
    path('inventory/categories/edit/<int:pk>/', views.edit_category, name='edit_category'),
    path('inventory/categories/delete/<int:pk>/', views.delete_category, name='delete_category'),
    
    # Inventory Transactions
    path('inventory/transactions/add/', views.record_transaction, name='record_transaction'),
    path('inventory/transactions/', views.transaction_history, name='transaction_history'),

    path('inventory/report/', views.inventory_report, name='inventory_report'),
    path('inventory/report/export/', views.export_inventory_report_csv, name='export_inventory_report_csv'),

    # Equipment
    path('equipment/', views.equipment_list, name='equipment_list'),
    path('equipment/add/', views.add_equipment, name='add_equipment'),
    path('equipment/edit/<int:pk>/', views.edit_equipment, name='edit_equipment'),
    path('equipment/report/', views.equipment_report, name='equipment_report'),

    # Admin Users
    path('manage-users/', views.user_list, name='user_list'),
    path('manage-users/add/', views.add_user, name='add_user'),
    path('manage-users/edit/<int:pk>/', views.edit_user, name='edit_user'),
    path('manage-users/delete/<int:pk>/', views.delete_user, name='delete_user'),
]