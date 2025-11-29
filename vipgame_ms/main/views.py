from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required , user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.db.models import Sum, Count
from datetime import datetime, timedelta
from django.views.generic import TemplateView
from django.db.models import Sum
from django.db.models.functions import ExtractMonth
import csv


from .models import (
    Equipment, InventoryCategory, InventoryItem, InventoryTransaction, User, TVChannel, TVSchedule, Booking, 
    FoodCategory, FoodItem, FoodOrder, OrderItem, Notification
)
from .forms import (
    CustomUserCreationForm, CustomUserChangeForm, CustomPasswordChangeForm, EquipmentForm, InventoryCategoryForm, InventoryItemForm, InventoryTransactionForm,
    TVScheduleForm, TVScheduleEditForm, BookingForm, 
    FoodOrderForm, OrderItemForm, TVReportForm, FoodSalesReportForm
)
from main import models



#home Views
class HomeView(TemplateView):
    template_name = 'main/home.html'

# Auth Views
def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'main/auth/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'main/auth/login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

# Profile Views
@login_required
def profile_view(request):
    return render(request, 'main/profile/profile.html')

@login_required
def edit_profile_view(request):
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = CustomUserChangeForm(instance=request.user)
    return render(request, 'main/profile/edit_profile.html', {'form': form})

@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully!')
            return redirect('profile')
    else:
        form = CustomPasswordChangeForm(request.user)
    return render(request, 'main/profile/change_password.html', {'form': form})

# Dashboard View
from django.core.serializers.json import DjangoJSONEncoder
import json
from decimal import Decimal

@login_required
def dashboard_view(request):
    # Mark notifications as read when viewing dashboard
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    
    # Get counts for dashboard cards
    tv_schedule_count = TVSchedule.objects.filter(created_by=request.user).count()
    booking_count = Booking.objects.filter(created_by=request.user).count()
    food_order_count = FoodOrder.objects.filter(created_by=request.user).count()
    active_tv_count = TVSchedule.objects.filter(
        created_by=request.user, 
        status='active'
    ).count()
    total_users = User.objects.count()
    
    # Calculate percentage changes (month-over-month comparison)
    today = datetime.now().date()
    current_month_start = today.replace(day=1)
    last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
    last_month_end = current_month_start - timedelta(days=1)
    
    # TV Schedule changes
    current_month_tv = TVSchedule.objects.filter(
        created_by=request.user,
        created_at__gte=current_month_start
    ).count()
    last_month_tv = TVSchedule.objects.filter(
        created_by=request.user,
        created_at__range=[last_month_start, last_month_end]
    ).count()
    tv_schedule_change = calculate_percentage_change(last_month_tv, current_month_tv)
    
    # Booking changes
    current_month_bookings = Booking.objects.filter(
        created_by=request.user,
        created_at__gte=current_month_start
    ).count()
    last_month_bookings = Booking.objects.filter(
        created_by=request.user,
        created_at__range=[last_month_start, last_month_end]
    ).count()
    booking_change = calculate_percentage_change(last_month_bookings, current_month_bookings)
    
    # User changes
    current_month_users = User.objects.filter(
        date_joined__gte=current_month_start
    ).count()
    last_month_users = User.objects.filter(
        date_joined__range=[last_month_start, last_month_end]
    ).count()
    user_change = calculate_percentage_change(last_month_users, current_month_users)
    
    # Active TV changes
    current_month_active_tv = TVSchedule.objects.filter(
        created_by=request.user,
        status='active',
        created_at__gte=current_month_start
    ).count()
    last_month_active_tv = TVSchedule.objects.filter(
        created_by=request.user,
        status='active',
        created_at__range=[last_month_start, last_month_end]
    ).count()
    active_tv_change = calculate_percentage_change(last_month_active_tv, current_month_active_tv)
    
    # Get monthly TV schedule sales data for chart (current year)
    year_start = today.replace(month=1, day=1)
    
    tv_sales = TVSchedule.objects.filter(
        created_by=request.user,
        date__year=2025,  # Focus on 2025 data
        status__in=['active', 'paid']
    ).annotate(
        month=ExtractMonth('date')
    ).values('month').annotate(
        total_amount=Sum('amount')
    ).order_by('month')
    
    # Prepare TV sales data for chart (all 12 months)
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    tv_sales_dates = []
    tv_sales_amounts = [0.0] * 12  # Initialize all months with 0
    
    # Fill in sales data for months that have data
    for sale in tv_sales:
        month_index = sale['month'] - 1
        tv_sales_amounts[month_index] = float(sale['total_amount'])
    
    context = {
        'tv_schedule_count': tv_schedule_count,
        'booking_count': booking_count,
        'food_order_count': food_order_count,
        'active_tv_count': active_tv_count,
        'total_users': total_users,
        'tv_schedule_change': tv_schedule_change,
        'booking_change': booking_change,
        'user_change': user_change,
        'active_tv_change': active_tv_change,
        'tv_sales_dates': json.dumps(month_names),
        'tv_sales_amounts': json.dumps(tv_sales_amounts),
    }
    return render(request, 'main/dashboard/dashboard.html', context)

def calculate_percentage_change(old_value, new_value):
    if old_value == 0:
        return 0
    return round(((new_value - old_value) / old_value) * 100)


# TV Schedule Views
@login_required
def tv_schedule_list_view(request):
    schedules = TVSchedule.objects.filter(created_by=request.user).order_by('-date', '-start_time')
    return render(request, 'main/tvschedule/tv_schedule_list.html', {'schedules': schedules})

@login_required
def add_tv_schedule_view(request):
    if request.method == 'POST':
        form = TVScheduleForm(request.POST)
        if form.is_valid():
            schedule = form.save(commit=False)
            schedule.created_by = request.user
            schedule.save()
            messages.success(request, 'TV Schedule added successfully!')
            return redirect('tv_schedule_list')
    else:
        form = TVScheduleForm()
    return render(request, 'main/tvschedule/add_tv_schedule.html', {'form': form})

@login_required
def edit_tv_schedule_view(request, pk):
    schedule = get_object_or_404(TVSchedule, pk=pk, created_by=request.user)
    if request.method == 'POST':
        form = TVScheduleEditForm(request.POST, instance=schedule)
        if form.is_valid():
            form.save()
            messages.success(request, 'TV Schedule updated successfully!')
            return redirect('tv_schedule_list')
    else:
        form = TVScheduleEditForm(instance=schedule)
    return render(request, 'main/tvschedule/edit_tv_schedule.html', {'form': form, 'schedule': schedule})

@login_required
def delete_tv_schedule_view(request, pk):
    schedule = get_object_or_404(TVSchedule, pk=pk, created_by=request.user)
    if request.method == 'POST':
        schedule.delete()
        messages.success(request, 'TV Schedule deleted successfully!')
        return redirect('tv_schedule_list')
    return render(request, 'main/tvschedule/delete_tv_schedule.html', {'schedule': schedule})

@login_required
def tv_schedule_receipt_view(request, pk):
    schedule = get_object_or_404(TVSchedule, pk=pk, created_by=request.user)
    return render(request, 'main/tvschedule/tv_schedule_receipt.html', {'schedule': schedule})

# Booking Views
@login_required
def booking_list_view(request):
    bookings = Booking.objects.filter(created_by=request.user).order_by('-date', '-time')
    return render(request, 'main/booking/booking_list.html', {'bookings': bookings})

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse

  # This is needed for AJAX calls without CSRF token
def add_booking_view(request):
    if request.method == 'POST':
        # Create a modified form that doesn't require created_by
        form_data = request.POST.copy()
        form = BookingForm(form_data)
        
        if form.is_valid():
            booking = form.save(commit=False)
            # Only set created_by if user is authenticated
            if request.user.is_authenticated:
                booking.created_by = request.user
            booking.save()
            
            # Return success response
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True})
            messages.success(request, 'Booking added successfully!')
            return redirect('home')  # Redirect to home or booking confirmation page
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = BookingForm()
    
    return render(request, 'main/booking/add_booking.html', {'form': form})

@login_required
def edit_booking_view(request, pk):
    booking = get_object_or_404(Booking, pk=pk, created_by=request.user)
    if request.method == 'POST':
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, 'Booking updated successfully!')
            return redirect('booking_list')
    else:
        form = BookingForm(instance=booking)
    return render(request, 'main/booking/edit_booking.html', {'form': form, 'booking': booking})

@login_required
def delete_booking_view(request, pk):
    booking = get_object_or_404(Booking, pk=pk, created_by=request.user)
    if request.method == 'POST':
        booking.delete()
        messages.success(request, 'Booking deleted successfully!')
        return redirect('booking_list')
    return render(request, 'main/booking/delete_booking.html', {'booking': booking})

# Food Order Views
@login_required
def food_menu_view(request):
    categories = FoodCategory.objects.all()
    food_items = FoodItem.objects.all()
    return render(request, 'main/food/food_menu.html', {'categories': categories, 'food_items': food_items})

@login_required
def create_food_order_view(request):
    if request.method == 'POST':
        order_form = FoodOrderForm(request.POST)
        if order_form.is_valid():
            order = order_form.save(commit=False)
            order.created_by = request.user
            order.total_amount = 0
            order.save()
            
            # Process order items
            for key, value in request.POST.items():
                if key.startswith('item_'):
                    item_id = key.split('_')[1]
                    quantity = int(value)
                    if quantity > 0:
                        food_item = FoodItem.objects.get(pk=item_id)
                        OrderItem.objects.create(
                            order=order,
                            food_item=food_item,
                            quantity=quantity,
                            price=food_item.price * quantity
                        )
            
            messages.success(request, 'Food order created successfully!')
            return redirect('food_order_list')
    else:
        order_form = FoodOrderForm()
    
    categories = FoodCategory.objects.all()
    food_items = FoodItem.objects.all()
    
    return render(request, 'main/food/create_food_order.html', {
        'order_form': order_form,
        'categories': categories,
        'food_items': food_items,
    })

@login_required
def food_order_list_view(request):
    orders = FoodOrder.objects.filter(created_by=request.user).order_by('-created_at')
    return render(request, 'main/food/food_order_list.html', {'orders': orders})

@login_required
def edit_food_order_view(request, pk):
    order = get_object_or_404(FoodOrder, pk=pk, created_by=request.user)
    
    if request.method == 'POST':
        order_form = FoodOrderForm(request.POST, instance=order)
        if order_form.is_valid():
            order_form.save()
            
            # Update order items
            for item in order.orderitem_set.all():
                quantity = int(request.POST.get(f'item_{item.food_item.id}', 0))
                if quantity > 0:
                    item.quantity = quantity
                    item.save()
                else:
                    item.delete()
            
            messages.success(request, 'Food order updated successfully!')
            return redirect('food_order_list')
    else:
        order_form = FoodOrderForm(instance=order)
    
    categories = FoodCategory.objects.all()
    food_items = FoodItem.objects.all()
    order_items = {item.food_item.id: item.quantity for item in order.orderitem_set.all()}
    
    return render(request, 'main/food/edit_food_order.html', {
        'order_form': order_form,
        'categories': categories,
        'food_items': food_items,
        'order_items': order_items,
        'order': order,
    })

@login_required
def delete_food_order_view(request, pk):
    order = get_object_or_404(FoodOrder, pk=pk, created_by=request.user)
    if request.method == 'POST':
        order.delete()
        messages.success(request, 'Food order deleted successfully!')
        return redirect('food_order_list')
    return render(request, 'main/food/delete_food_order.html', {'order': order})

@login_required
def food_order_receipt_view(request, pk):
    order = get_object_or_404(FoodOrder, pk=pk, created_by=request.user)
    return render(request, 'main/food/food_order_receipt.html', {'order': order})

# Report Views
@login_required
def tv_report_view(request):
    if request.method == 'POST':
        form = TVReportForm(request.POST)
        if form.is_valid():
            from_date = form.cleaned_data['from_date']
            to_date = form.cleaned_data['to_date']
            tv_channel = form.cleaned_data['tv_channel']
            
            schedules = TVSchedule.objects.filter(
                created_by=request.user,
                date__range=[from_date, to_date]
            )
            
            if tv_channel:
                schedules = schedules.filter(tv_channel=tv_channel)
            
            total_amount = schedules.aggregate(Sum('amount'))['amount__sum'] or 0
            schedule_count = schedules.count()
            
            return render(request, 'main/reports/tv_report_result.html', {
                'form': form,
                'schedules': schedules,
                'total_amount': total_amount,
                'schedule_count': schedule_count,
                'from_date': from_date,
                'to_date': to_date,
                'tv_channel': tv_channel,
            })
    else:
        form = TVReportForm()
    
    return render(request, 'main/reports/tv_report.html', {'form': form})

@login_required
def food_sales_report_view(request):
    if request.method == 'POST':
        form = FoodSalesReportForm(request.POST)
        if form.is_valid():
            from_date = form.cleaned_data['from_date']
            to_date = form.cleaned_data['to_date']
            
            orders = FoodOrder.objects.filter(
                created_by=request.user,
                created_at__date__range=[from_date, to_date],
                status='completed'
            )
            
            total_sales = orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
            order_count = orders.count()
            
            # Get top selling items
            top_items = OrderItem.objects.filter(
                order__in=orders
            ).values(
                'food_item__name'
            ).annotate(
                total_quantity=Sum('quantity'),
                total_sales=Sum('price')
            ).order_by('-total_sales')[:5]
            
            return render(request, 'main/reports/food_sales_report_result.html', {
                'form': form,
                'orders': orders,
                'total_sales': total_sales,
                'order_count': order_count,
                'top_items': top_items,
                'from_date': from_date,
                'to_date': to_date,
            })
    else:
        form = FoodSalesReportForm()
    
    return render(request, 'main/reports/food_sales_report.html', {'form': form})

@login_required
def export_tv_report_csv(request):
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    tv_channel_id = request.GET.get('tv_channel')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="tv_schedule_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Date', 'TV Channel', 'Start Time', 'End Time', 'Duration', 'Amount', 'Status'])
    
    schedules = TVSchedule.objects.filter(
        created_by=request.user,
        date__range=[from_date, to_date]
    )
    
    if tv_channel_id:
        schedules = schedules.filter(tv_channel_id=tv_channel_id)
    
    for schedule in schedules:
        writer.writerow([
            schedule.date,
            schedule.tv_channel,
            schedule.start_time,
            schedule.end_time,
            schedule.duration,
            schedule.amount,
            schedule.get_status_display(),
        ])
    
    return response

@login_required
def export_food_sales_report_csv(request):
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="food_sales_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Order ID', 'Customer', 'Date', 'Total Amount', 'Status'])
    
    orders = FoodOrder.objects.filter(
        created_by=request.user,
        created_at__date__range=[from_date, to_date],
        status='completed'
    )
    
    for order in orders:
        writer.writerow([
            order.id,
            order.customer_name,
            order.created_at.date(),
            order.total_amount,
            order.get_status_display(),
        ])
    
    return response

# AJAX Views
@login_required
def get_notifications(request):
    notifications = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).order_by('-created_at')[:10]
    
    data = [{
        'message': n.message,
        'created_at': n.created_at.strftime('%Y-%m-%d %H:%M'),
        'url': n.related_url or '#'
    } for n in notifications]
    
    return JsonResponse({'notifications': data})

@login_required
def mark_notification_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.is_read = True
    notification.save()
    return JsonResponse({'success': True})















from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.http import HttpResponse
import csv
from .models import FoodOrder, FoodItem, OrderItem, FoodCategory
from .forms import FoodOrderForm, FoodItemForm, FoodCategoryForm, FoodSalesReportForm

@login_required
def pos_dashboard(request):
    categories = FoodCategory.objects.all().only('id', 'name')  # Only select needed fields
    food_items = FoodItem.objects.filter(is_available=True)
    active_orders = FoodOrder.objects.filter(status__in=['pending', 'preparing']).order_by('-created_at')
    
    return render(request, 'pos/dashboard.html', {
        'categories': categories,
        'food_items': food_items,
        'active_orders': active_orders,
    })

@login_required
def create_order(request):
    if request.method == 'POST':
        order_form = FoodOrderForm(request.POST)
        if order_form.is_valid():
            order = order_form.save(commit=False)
            order.created_by = request.user
            order.save()
            
            for key, value in request.POST.items():
                if key.startswith('item_') and int(value) > 0:
                    item_id = key.split('_')[1]
                    quantity = int(value)
                    food_item = FoodItem.objects.get(id=item_id)
                    OrderItem.objects.create(
                        order=order,
                        food_item=food_item,
                        quantity=quantity,
                        price=food_item.price * quantity
                    )
            
            messages.success(request, 'Order created successfully!')
            return redirect('order_detail', pk=order.id)
    else:
        order_form = FoodOrderForm()
    
    categories = FoodCategory.objects.all()
    food_items = FoodItem.objects.filter(is_available=True)
    
    return render(request, 'pos/create_order.html', {
        'order_form': order_form,
        'categories': categories,
        'food_items': food_items,
    })

@login_required
def order_detail(request, pk):
    order = get_object_or_404(FoodOrder, pk=pk)
    return render(request, 'pos/order_detail.html', {'order': order})

@login_required
def update_order_status(request, pk, status):
    order = get_object_or_404(FoodOrder, pk=pk)
    order.status = status
    order.save()
    messages.success(request, f'Order status updated to {order.get_status_display()}')
    return redirect('order_detail', pk=order.id)

@login_required
def order_list(request):
    orders = FoodOrder.objects.all().order_by('-created_at')
    return render(request, 'pos/order_list.html', {'orders': orders})

@login_required
def manage_menu(request):
    categories = FoodCategory.objects.all()
    food_items = FoodItem.objects.all()
    return render(request, 'pos/manage_menu.html', {
        'categories': categories,
        'food_items': food_items,
    })

@login_required
def add_category(request):
    if request.method == 'POST':
        form = FoodCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added successfully!')
            return redirect('manage_menu')
    else:
        form = FoodCategoryForm()
    return render(request, 'pos/add_category.html', {'form': form})

@login_required
def add_food_item(request):
    if request.method == 'POST':
        form = FoodItemForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Food item added successfully!')
            return redirect('manage_menu')
    else:
        form = FoodItemForm()
    return render(request, 'pos/add_food_item.html', {'form': form})

@login_required
def edit_food_item(request, pk):
    food_item = get_object_or_404(FoodItem, pk=pk)
    
    if request.method == 'POST':
        form = FoodItemForm(request.POST, request.FILES, instance=food_item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Food item updated successfully!')
            return redirect('manage_menu')
    else:
        form = FoodItemForm(instance=food_item)
    
    context = {
        'form': form,
        'food_item': food_item,
        'title': 'Edit Food Item'
    }
    return render(request, 'pos/edit_food_item.html', context)

@login_required
def sales_report(request):
    if request.method == 'POST':
        form = FoodSalesReportForm(request.POST)
        if form.is_valid():
            from_date = form.cleaned_data['from_date']
            to_date = form.cleaned_data['to_date']
            
            orders = FoodOrder.objects.filter(
                created_at__date__range=[from_date, to_date],
                status='completed'
            )
            
            total_sales = orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
            order_count = orders.count()
            
            top_items = OrderItem.objects.filter(
                order__in=orders
            ).values(
                'food_item__name'
            ).annotate(
                total_quantity=Sum('quantity'),
                total_sales=Sum('price')
            ).order_by('-total_sales')[:5]
            
            return render(request, 'pos/sales_report_result.html', {
                'form': form,
                'orders': orders,
                'total_sales': total_sales,
                'order_count': order_count,
                'top_items': top_items,
                'from_date': from_date,
                'to_date': to_date,
            })
    else:
        form = FoodSalesReportForm()
    
    return render(request, 'pos/sales_report.html', {'form': form})

@login_required
def export_sales_report(request):
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="sales_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Order ID', 'Customer', 'Date', 'Total Amount', 'Status'])
    
    orders = FoodOrder.objects.filter(
        created_at__date__range=[from_date, to_date],
        status='completed'
    )
    
    for order in orders:
        writer.writerow([
            order.id,
            order.customer_name,
            order.created_at.date(),
            order.total_amount,
            order.get_status_display(),
        ])
    
    return response


#category 

@login_required
def category_list(request):
    categories = InventoryCategory.objects.annotate(
        item_count=Count('items')
    ).order_by('name')
    return render(request, 'inventory/category_list.html', {'categories': categories})

@login_required
def add_category(request):
    if request.method == 'POST':
        form = InventoryCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added successfully!')
            return redirect('category_list')
    else:
        form = InventoryCategoryForm()
    return render(request, 'inventory/category_form.html', {'form': form, 'title': 'Add Category'})

@login_required
def edit_category(request, pk):
    category = get_object_or_404(InventoryCategory, pk=pk)
    if request.method == 'POST':
        form = InventoryCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully!')
            return redirect('category_list')
    else:
        form = InventoryCategoryForm(instance=category)
    return render(request, 'inventory/category_form.html', {'form': form, 'title': 'Edit Category'})

@login_required
def delete_category(request, pk):
    category = get_object_or_404(InventoryCategory, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted successfully!')
        return redirect('category_list')
    return render(request, 'inventory/category_confirm_delete.html', {'category': category})

@login_required
def inventory_dashboard(request):
    # Inventory summary
    total_items = InventoryItem.objects.count()
    low_stock_items = InventoryItem.objects.filter(
        quantity__lte=models.F('low_stock_threshold')
    ).count()
    total_inventory_value = InventoryItem.objects.aggregate(
        total_value=Sum(models.F('quantity') * models.F('cost_per_unit'))
    )['total_value'] or 0
    
    # Recent activity
    recent_items = InventoryItem.objects.order_by('-updated_at')[:5]
    recent_transactions = InventoryTransaction.objects.order_by('-created_at')[:5]
    
    context = {
        'total_items': total_items,
        'low_stock_items': low_stock_items,
        'total_inventory_value': total_inventory_value,
        'recent_items': recent_items,
        'recent_transactions': recent_transactions,
    }
    return render(request, 'inventory/dashboard.html', context)

@login_required
def inventory_list(request):
    category_id = request.GET.get('category')
    items = InventoryItem.objects.all().order_by('name')
    
    if category_id:
        items = items.filter(category_id=category_id)
    
    categories = InventoryCategory.objects.all()
    return render(request, 'inventory/item_list.html', {
        'items': items,
        'categories': categories,
        'selected_category': int(category_id) if category_id else None
    })

@login_required
def inventory_detail(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk)
    transactions = item.transactions.order_by('-created_at')[:10]
    return render(request, 'inventory/item_detail.html', {
        'item': item,
        'transactions': transactions
    })


# Inventory Views
@login_required
def inventory_dashboard(request):
    low_stock_items = InventoryItem.objects.filter(
        quantity__lte=models.F('low_stock_threshold')
    ).order_by('quantity')
    
    equipment_status = Equipment.objects.values(
        'status'
    ).annotate(
        count=Count('id')
    ).order_by('status')
    
    recent_transactions = InventoryTransaction.objects.order_by('-created_at')[:10]
    
    context = {
        'low_stock_items': low_stock_items,
        'equipment_status': equipment_status,
        'recent_transactions': recent_transactions,
    }
    return render(request, 'inventory/dashboard.html', context)

@login_required
def inventory_list(request):
    items = InventoryItem.objects.all().order_by('name')
    return render(request, 'inventory/list.html', {'items': items})

@login_required
def add_inventory_item(request):
    if request.method == 'POST':
        form = InventoryItemForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Inventory item added successfully!')
            return redirect('inventory_list')
    else:
        form = InventoryItemForm()
    return render(request, 'inventory/add_item.html', {'form': form})

@login_required
def edit_inventory_item(request, pk):
    item = get_object_or_404(InventoryItem, pk=pk)
    if request.method == 'POST':
        form = InventoryItemForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Inventory item updated successfully!')
            return redirect('inventory_list')
    else:
        form = InventoryItemForm(instance=item)
    return render(request, 'inventory/edit_item.html', {'form': form, 'item': item})

@login_required
def record_transaction(request):
    if request.method == 'POST':
        form = InventoryTransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.created_by = request.user
            transaction.save()
            messages.success(request, 'Transaction recorded successfully!')
            return redirect('inventory_dashboard')
    else:
        form = InventoryTransactionForm()
    return render(request, 'inventory/record_transaction.html', {'form': form})

@login_required
def transaction_history(request):
    transactions = InventoryTransaction.objects.all().order_by('-created_at')
    return render(request, 'inventory/transactions.html', {'transactions': transactions})

# Equipment Views
@login_required
def equipment_list(request):
    equipment_list = Equipment.objects.all().order_by('name')
    return render(request, 'equipment/list.html', {'equipment_list': equipment_list})

@login_required
def add_equipment(request):
    if request.method == 'POST':
        form = EquipmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Equipment added successfully!')
            return redirect('equipment_list')
    else:
        form = EquipmentForm()
    return render(request, 'equipment/add.html', {'form': form})

@login_required
def edit_equipment(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)
    if request.method == 'POST':
        form = EquipmentForm(request.POST, instance=equipment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Equipment updated successfully!')
            return redirect('equipment_list')
    else:
        form = EquipmentForm(instance=equipment)
    return render(request, 'equipment/edit.html', {'form': form, 'equipment': equipment})

@login_required
def equipment_report(request):
    status_counts = Equipment.objects.values('status').annotate(count=Count('id'))
    return render(request, 'equipment/report.html', {'status_counts': status_counts})

# Admin-only User Management Views
@login_required
@user_passes_test(lambda u: u.is_superuser)
def user_list(request):
    users = User.objects.all().order_by('-date_joined')
    return render(request, 'admin/users/list.html', {'users': users})

@login_required
@user_passes_test(lambda u: u.is_superuser)
def add_user(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'User {user.username} created successfully!')
            return redirect('user_list')
    else:
        form = CustomUserCreationForm()
    return render(request, 'admin/users/add.html', {'form': form})

@login_required
@user_passes_test(lambda u: u.is_superuser)
def edit_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, f'User {user.username} updated successfully!')
            return redirect('user_list')
    else:
        form = CustomUserChangeForm(instance=user)
    return render(request, 'admin/users/edit.html', {'form': form, 'user': user})

@login_required
@user_passes_test(lambda u: u.is_superuser)
def delete_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'User {username} deleted successfully!')
        return redirect('user_list')
    return render(request, 'admin/users/delete.html', {'user': user})


from django.shortcuts import render
from django.db.models import Q, Count, Sum, F
from django.http import HttpResponse
from django.utils import timezone
from datetime import datetime, timedelta
import csv
from io import StringIO

from .models import InventoryItem, InventoryCategory, InventoryTransaction

def inventory_report(request):
    categories = InventoryCategory.objects.all()
    report_data = None
    
    # Get filter parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    category_id = request.GET.get('category')
    status = request.GET.get('status')
    
    if any([start_date, end_date, category_id, status]):
        # Prepare filters
        item_filters = Q()
        transaction_filters = Q()
        
        # Date filters
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            transaction_filters &= Q(created_at__gte=start_date)
            item_filters &= Q(updated_at__gte=start_date)
        
        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date() + timedelta(days=1)
            transaction_filters &= Q(created_at__lt=end_date)
            item_filters &= Q(updated_at__lt=end_date)
        
        # Category filter
        if category_id:
            item_filters &= Q(category_id=category_id)
            transaction_filters &= Q(item__category_id=category_id)
        
        # Status filter
        if status == 'low_stock':
            item_filters &= Q(quantity__lte=F('low_stock_threshold'))
        elif status == 'in_stock':
            item_filters &= Q(quantity__gt=F('low_stock_threshold'))
        
        # Get filtered data with annotated calculated_value
        items = InventoryItem.objects.filter(item_filters).annotate(
            calculated_value=F('quantity') * F('cost_per_unit')
        ).order_by('name')
        
        transactions = InventoryTransaction.objects.filter(transaction_filters).order_by('-created_at')[:50]
        
        # Calculate report statistics
        total_items = items.count()
        low_stock_items = items.filter(quantity__lte=F('low_stock_threshold')).count()
        total_value = sum(item.calculated_value for item in items if item.calculated_value is not None)
        transaction_count = transactions.count()
        
        report_data = {
            'items': items,
            'transactions': transactions,
            'total_items': total_items,
            'low_stock_items': low_stock_items,
            'total_value': total_value,
            'transaction_count': transaction_count,
        }
    
    return render(request, 'inventory/inventory_report.html', {
        'report_data': report_data,
        'categories': categories,
    })

def export_inventory_report_csv(request):
    # Get filter parameters from request
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    category_id = request.GET.get('category')
    status = request.GET.get('status')
    
    # Prepare filters
    item_filters = Q()
    
    # Date filters
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        item_filters &= Q(updated_at__gte=start_date)
    
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date() + timedelta(days=1)
        item_filters &= Q(updated_at__lt=end_date)
    
    # Category filter
    if category_id:
        item_filters &= Q(category_id=category_id)
    
    # Status filter
    if status == 'low_stock':
        item_filters &= Q(quantity__lte=F('low_stock_threshold'))
    elif status == 'in_stock':
        item_filters &= Q(quantity__gt=F('low_stock_threshold'))
    
    # Get filtered items with annotated calculated_value
    items = InventoryItem.objects.filter(item_filters).annotate(
        calculated_value=F('quantity') * F('cost_per_unit')
    ).order_by('name')
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory_report.csv"'
    
    writer = csv.writer(response)
    
    # Write header
    writer.writerow([
        'Name', 'Category', 'Quantity', 
        'Low Stock Threshold', 'Unit Cost', 
        'Total Value', 'Supplier', 'Status', 'Last Updated'
    ])
    
    # Write data rows
    for item in items:
        writer.writerow([
            item.name,
            item.category.name if item.category else '',
            item.quantity,
            item.low_stock_threshold,
            item.cost_per_unit or '',
            item.calculated_value if item.calculated_value is not None else '',
            item.supplier or '',
            'Low Stock' if item.is_low_stock else 'In Stock',
            item.updated_at.strftime('%Y-%m-%d %H:%M'),
        ])
    
    return response




