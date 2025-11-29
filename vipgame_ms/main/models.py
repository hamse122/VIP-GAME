from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.db.models import F  # Add this import
from django.core.validators import MinValueValidator
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    # Role Choices
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', _('Admin')
        GAMING = 'GAMING', _('Gaming Staff')

    # Status Choices
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', _('Active')
        ON_LEAVE = 'ON_LEAVE', _('On Leave')
        INACTIVE = 'INACTIVE', _('Inactive')

    # Core Fields
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        null=True,
        blank=True,
        default='profile_pics/default.png',
        verbose_name=_('Profile Picture')
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name=_('Phone Number')
    )

    # Role and Status Fields
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.GAMING,
        verbose_name=_('Role')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name=_('Status')
    )

    # Additional Fields
    hire_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('Hire Date')
    )
    leave_start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('Leave Start Date')
    )
    leave_end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('Leave End Date')
    )

    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        ordering = ['-date_joined']
        permissions = [
            ('can_manage_fast_food', 'Can manage fast food operations'),
            ('can_manage_gaming', 'Can manage gaming operations'),
        ]

    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"

    @property
    def is_active_status(self):
        return self.status == User.Status.ACTIVE

    @property
    def is_on_leave(self):
        return self.status == User.Status.ON_LEAVE

    def save(self, *args, **kwargs):
        # Automatically set role to ADMIN for superusers
        if self.is_superuser:
            self.role = User.Role.ADMIN
        super().save(*args, **kwargs)

    def get_role_badge(self):
        role_classes = {
            User.Role.ADMIN: 'badge bg-danger',
            User.Role.FAST_FOOD: 'badge bg-primary',
            User.Role.GAMING: 'badge bg-success',
        }
        return f'<span class="{role_classes[self.role]}">{self.get_role_display()}</span>'

    def get_status_badge(self):
        status_classes = {
            User.Status.ACTIVE: 'badge bg-success',
            User.Status.ON_LEAVE: 'badge bg-warning text-dark',
            User.Status.INACTIVE: 'badge bg-secondary',
        }
        return f'<span class="{status_classes[self.status]}">{self.get_status_display()}</span>'

class TVChannel(models.Model):
    name = models.CharField(max_length=50)
    channel_number = models.IntegerField(unique=True)

    def __str__(self):
        return f"TV{self.channel_number} - {self.name}"

class TVSchedule(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('open', 'Open'),
        ('paid', 'Paid'),
        ('non-paid', 'Non-Paid'),
    ]
    
    tv_channel = models.ForeignKey(TVChannel, on_delete=models.CASCADE)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open')
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, default=None)
    created_by = models.ForeignKey('User', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def duration(self):
        start = timezone.datetime.combine(self.date, self.start_time)
        end = timezone.datetime.combine(self.date, self.end_time)
        duration = end - start
        hours, remainder = divmod(duration.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{hours}h {minutes}m"

    def __str__(self):
        return f"{self.tv_channel} - {self.date} {self.start_time} to {self.end_time}"

class Booking(models.Model):
    PS_TYPE_CHOICES = [
        ('PS4', 'PlayStation 4'),
        ('PS5', 'PlayStation 5'),
    ]
    
    customer_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    ps_type = models.CharField(max_length=3, choices=PS_TYPE_CHOICES)
    date = models.DateField()
    time = models.TimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Make created_by optional (null=True, blank=True)
    created_by = models.ForeignKey('User', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.customer_name} - {self.ps_type} - {self.date} {self.time}"

class FoodCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class FoodItem(models.Model):
    category = models.ForeignKey(FoodCategory, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='food_items/', blank=True, null=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True) 
    
    def __str__(self):
        return f"{self.name} (${self.price})"

class FoodOrder(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready for Pickup'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    customer_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_by = models.ForeignKey('User', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"Order #{self.id} - {self.customer_name}"
    
    def update_total(self):
        self.total_amount = sum(item.price for item in self.orderitem_set.all())
        self.save()

class OrderItem(models.Model):
    order = models.ForeignKey(FoodOrder, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"{self.quantity}x {self.food_item.name} for Order #{self.order.id}"
    
    def save(self, *args, **kwargs):
        self.price = self.food_item.price * self.quantity
        super().save(*args, **kwargs)
        self.order.update_total()

class Notification(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    related_url = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.message
    

# Add to your existing models.py

class Equipment(models.Model):
    STATUS_CHOICES = [
        ('working', 'Working'),
        ('maintenance', 'Under Maintenance'),
        ('broken', 'Broken'),
        ('retired', 'Retired'),
    ]
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='working')
    purchase_date = models.DateField(null=True, blank=True)
    last_maintenance = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"

class InventoryCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Inventory Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name

class InventoryItem(models.Model):
    name = models.CharField(max_length=100)
    category = models.ForeignKey(
        InventoryCategory, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='items'
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    low_stock_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=5)
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    supplier = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = "Inventory Items"
    
    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_threshold
    
    @property
    def total_value(self):
        if self.cost_per_unit:
            return self.quantity * self.cost_per_unit
        return 0
    
    def __str__(self):
        return f"{self.name} (Qty: {self.quantity})"

class InventoryTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('purchase', 'Purchase'),
        ('usage', 'Usage'),
        ('adjustment', 'Adjustment'),
        ('waste', 'Waste'),
    ]
    
    item = models.ForeignKey(
        InventoryItem, 
        on_delete=models.CASCADE,
        related_name='transactions'  # Add this line
    )
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update inventory item quantity
        if self.transaction_type == 'purchase':
            self.item.quantity += self.quantity
        else:  # usage, adjustment, waste
            self.item.quantity -= self.quantity
        self.item.save()
    
    def __str__(self):
        return f"{self.get_transaction_type_display()} of {self.quantity} {self.item.name}"