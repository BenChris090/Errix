from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid
from django.core.validators import MinValueValidator

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name

class Product(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('out_of_stock', 'Out of Stock'),
    ]
    
    id = models.CharField(max_length=50, primary_key=True)
    name = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    image_url = models.URLField(blank=True)
    image = models.ImageField(upload_to='product_images/', blank=True, null=True)
    stock_quantity = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - ₦{self.price}"

    @property
    def display_image(self):
        """Returns the primary image for display (uploaded image takes precedence over URL)"""
        if self.image:
            return self.image.url
        elif self.image_url:
            return self.image_url
        return None
    
    @property
    def has_image(self):
        """Returns True if the product has any image (uploaded or URL)"""
        return bool(self.image or self.image_url)

class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, default='Nigeria')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.full_name} ({self.email})"
    

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    
    order_id = models.CharField(max_length=50, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='orders')
    products = models.ManyToManyField(Product, through='OrderItem')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    shipping_address = models.TextField()
    payment_reference = models.CharField(max_length=50, unique=True, null=True, blank=True)
    payment_status = models.CharField(max_length=20, default='pending')
    payment_method = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order {self.order_id} - {self.customer.full_name} - ₦{self.total_amount}"
    
    def save(self, *args, **kwargs):
        if not self.order_id:
            self.order_id = f"ERX-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"{self.quantity}x {self.product.name} in Order {self.order.order_id}"

class Analytics(models.Model):
    page = models.CharField(max_length=200)
    action = models.CharField(max_length=100)
    visitor_id = models.CharField(max_length=100)
    timestamp = models.DateTimeField(default=timezone.now)
    user_agent = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    referrer = models.URLField(blank=True)
    session_id = models.CharField(max_length=100, blank=True)
    details = models.JSONField(default=dict, blank=True)
    
    class Meta:
        verbose_name_plural = "Analytics"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp']),
            models.Index(fields=['page', 'action']),
            models.Index(fields=['visitor_id']),
        ]
    
    def __str__(self):
        return f"{self.action} on {self.page} by {self.visitor_id} at {self.timestamp}"

class Campaign(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('draft', 'Draft'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    budget = models.DecimalField(max_digits=10, decimal_places=2)
    spent_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    target_audience = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.status} - ₦{self.spent_amount}/{self.budget}"

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(max_length=40, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        if self.user:
            return f"Cart for {self.user.username}"
        return f"Cart {self.session_key}"
    
    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    @property
    def total_price(self):
        return sum(item.total_price for item in self.items.all())

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('cart', 'product')
    
    def __str__(self):
        return f"{self.quantity}x {self.product.name} in {self.cart}"
    
    @property
    def total_price(self):
        return self.product.price * self.quantity

class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(max_length=40, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        if self.user:
            return f"Wishlist for {self.user.username}"
        return f"Wishlist {self.session_key}"
    
    @property
    def total_items(self):
        return self.items.count()

class WishlistItem(models.Model):
    wishlist = models.ForeignKey(Wishlist, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('wishlist', 'product')
    
    def __str__(self):
        return f"{self.product.name} in {self.wishlist}"

class SaveForLater(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(max_length=40, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        if self.user:
            return f"Save for Later for {self.user.username}"
        return f"Save for Later {self.session_key}"

class SaveForLaterItem(models.Model):
    save_for_later = models.ForeignKey(SaveForLater, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"

    class Meta:
        unique_together = ('save_for_later', 'product')


# Analytics Models for Live Data Tracking
class PageView(models.Model):
    page = models.CharField(max_length=200)
    visitor_ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, blank=True)
    referrer = models.URLField(blank=True)
    is_mobile = models.BooleanField(default=False)
    is_bot = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp']),
            models.Index(fields=['page']),
            models.Index(fields=['session_id']),
        ]
    
    def __str__(self):
        return f"{self.page} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"


class UserSession(models.Model):
    session_id = models.CharField(max_length=100, unique=True)
    start_time = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    page_views = models.IntegerField(default=0)
    visitor_ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    is_mobile = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-last_activity']
    
    def __str__(self):
        return f"Session {self.session_id[:8]}... - {self.page_views} views"


class VisitorAnalytics(models.Model):
    date = models.DateField(unique=True)
    total_visitors = models.IntegerField(default=0)
    unique_visitors = models.IntegerField(default=0)
    page_views = models.IntegerField(default=0)
    mobile_visitors = models.IntegerField(default=0)
    desktop_visitors = models.IntegerField(default=0)
    bot_visits = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-date']
        verbose_name_plural = "Visitor Analytics"
    
    def __str__(self):
        return f"{self.date} - {self.total_visitors} visitors, {self.page_views} views"


class ProductAnalytics(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    date = models.DateField()
    views = models.IntegerField(default=0)
    add_to_cart_count = models.IntegerField(default=0)
    wishlist_adds = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ('product', 'date')
        ordering = ['-date', '-views']
    
    def __str__(self):
        return f"{self.product.name} - {self.date} - {self.views} views"


# Customer Habit and Behavioral Analytics Models
class CustomerBehavior(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, null=True, blank=True)
    session_id = models.CharField(max_length=100)
    date = models.DateField()
    
    # Browsing behavior
    pages_visited = models.IntegerField(default=0)
    time_on_site = models.IntegerField(default=0)  # in seconds
    bounce_rate = models.BooleanField(default=False)  # left after 1 page
    
    # Shopping behavior
    products_viewed = models.IntegerField(default=0)
    cart_additions = models.IntegerField(default=0)
    wishlist_additions = models.IntegerField(default=0)
    checkout_attempts = models.IntegerField(default=0)
    completed_purchases = models.IntegerField(default=0)
    
    # Device and time patterns
    device_type = models.CharField(max_length=20, choices=[
        ('mobile', 'Mobile'),
        ('desktop', 'Desktop'),
        ('tablet', 'Tablet')
    ])
    visit_time = models.TimeField()
    visit_day = models.CharField(max_length=10, choices=[
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday')
    ])
    
    class Meta:
        unique_together = ('session_id', 'date')
        ordering = ['-date']
    
    def __str__(self):
        return f"Behavior - {self.session_id[:8]}... - {self.date}"


class CustomerSegment(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    
    # Segment criteria
    min_orders = models.IntegerField(default=0)
    max_orders = models.IntegerField(null=True, blank=True)
    min_total_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_total_spent = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    min_visits = models.IntegerField(default=0)
    max_visits = models.IntegerField(null=True, blank=True)
    
    # Behavioral criteria
    preferred_device = models.CharField(max_length=20, choices=[
        ('mobile', 'Mobile'),
        ('desktop', 'Desktop'),
        ('tablet', 'Tablet'),
        ('any', 'Any')
    ], default='any')
    
    preferred_time = models.CharField(max_length=20, choices=[
        ('morning', 'Morning (6AM-12PM)'),
        ('afternoon', 'Afternoon (12PM-6PM)'),
        ('evening', 'Evening (6PM-12AM)'),
        ('night', 'Night (12AM-6AM)'),
        ('any', 'Any')
    ], default='any')
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def get_customer_count(self):
        """Get number of customers in this segment"""
        return self.customers.count()


class CustomerPreference(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, null=True, blank=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, null=True, blank=True)
    
    # Preference strength (1-10)
    preference_score = models.IntegerField(choices=[(i, i) for i in range(1, 11)], default=5)
    
    # Interaction types
    views = models.IntegerField(default=0)
    cart_additions = models.IntegerField(default=0)
    wishlist_additions = models.IntegerField(default=0)
    purchases = models.IntegerField(default=0)
    
    # Last interaction
    last_interaction = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('customer', 'category', 'product')
        ordering = ['-preference_score', '-last_interaction']
    
    def __str__(self):
        if self.product:
            return f"{self.customer.name} - {self.product.name} (Score: {self.preference_score})"
        elif self.category:
            return f"{self.customer.name} - {self.category.name} (Score: {self.preference_score})"
        return f"{self.customer.name} - General (Score: {self.preference_score})"


class CustomerJourney(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, null=True, blank=True)
    session_id = models.CharField(max_length=100)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    
    # Journey stages
    STAGE_CHOICES = [
        ('landing', 'Landing Page'),
        ('browsing', 'Product Browsing'),
        ('product_view', 'Product Detail'),
        ('cart', 'Shopping Cart'),
        ('checkout', 'Checkout'),
        ('purchase', 'Purchase Complete'),
        ('abandoned', 'Abandoned')
    ]
    
    current_stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default='landing')
    stages_completed = models.JSONField(default=list)  # List of completed stages
    
    # Journey metrics
    total_pages = models.IntegerField(default=0)
    total_time = models.IntegerField(default=0)  # in seconds
    conversion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # percentage
    
    class Meta:
        ordering = ['-start_time']
    
    def __str__(self):
        return f"Journey - {self.session_id[:8]}... - {self.current_stage}"
    
    def complete_stage(self, stage):
        """Mark a stage as completed"""
        if stage not in self.stages_completed:
            self.stages_completed.append(stage)
            self.save()
    
    def calculate_conversion_rate(self):
        """Calculate conversion rate based on stages completed"""
        if self.stages_completed:
            self.conversion_rate = (len(self.stages_completed) / len(self.STAGE_CHOICES)) * 100
            self.save()
        return self.conversion_rate


class RecentImpact(models.Model):
    CATEGORY_CHOICES = [
        ('web_design', 'Web Design'),
        ('mobile_app', 'Mobile App'),
        ('branding', 'Branding'),
        ('marketing', 'Marketing'),
        ('consulting', 'Consulting'),
        ('other', 'Other'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    client_name = models.CharField(max_length=200, blank=True)
    project_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    impact_date = models.DateField()
    image = models.ImageField(upload_to='impact_images/', null=True, blank=True)
    metrics = models.JSONField(default=dict, blank=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-impact_date', '-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.get_category_display()}"

# New Models for Comprehensive Admin Dashboard

class FlashSale(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('scheduled', 'Scheduled'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('draft', 'Draft'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    max_discount_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    minimum_purchase = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_uses = models.PositiveIntegerField(null=True, blank=True)
    current_uses = models.PositiveIntegerField(default=0)
    products = models.ManyToManyField(Product, related_name='flash_sales')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.discount_percentage}% off"

class Discount(models.Model):
    TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
        ('free_shipping', 'Free Shipping'),
        ('buy_one_get_one', 'Buy One Get One'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('expired', 'Expired'),
    ]
    
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField()
    discount_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_purchase = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    maximum_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    max_uses = models.PositiveIntegerField(null=True, blank=True)
    current_uses = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    applicable_products = models.ManyToManyField(Product, blank=True, related_name='discounts')
    applicable_categories = models.ManyToManyField(Category, blank=True, related_name='discounts')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.code} - {self.name}"

class Transaction(models.Model):
    TYPE_CHOICES = [
        ('sale', 'Sale'),
        ('refund', 'Refund'),
        ('chargeback', 'Chargeback'),
        ('fee', 'Fee'),
        ('adjustment', 'Adjustment'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    transaction_id = models.CharField(max_length=100, unique=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='NGN')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    payment_method = models.CharField(max_length=50)
    gateway_response = models.JSONField(default=dict, blank=True)
    transaction_date = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-transaction_date']
    
    def __str__(self):
        return f"{self.transaction_id} - {self.amount} {self.currency}"

class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('marketing', 'Marketing'),
        ('operations', 'Operations'),
        ('inventory', 'Inventory'),
        ('utilities', 'Utilities'),
        ('rent', 'Rent'),
        ('salaries', 'Salaries'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('paid', 'Paid'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    expense_date = models.DateField()
    receipt = models.FileField(upload_to='expense_receipts/', null=True, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_expenses')
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-expense_date']
    
    def __str__(self):
        return f"{self.title} - {self.amount} NGN"

class Integration(models.Model):
    PROVIDER_CHOICES = [
        ('stripe', 'Stripe'),
        ('paystack', 'Paystack'),
        ('flutterwave', 'Flutterwave'),
        ('mailchimp', 'Mailchimp'),
        ('sendgrid', 'SendGrid'),
        ('google_analytics', 'Google Analytics'),
        ('facebook_pixel', 'Facebook Pixel'),
        ('shopify', 'Shopify'),
        ('woocommerce', 'WooCommerce'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('error', 'Error'),
        ('testing', 'Testing'),
    ]
    
    name = models.CharField(max_length=200)
    provider = models.CharField(max_length=50, choices=PROVIDER_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inactive')
    api_key = models.CharField(max_length=255, blank=True)
    api_secret = models.CharField(max_length=255, blank=True)
    webhook_url = models.URLField(blank=True)
    settings = models.JSONField(default=dict, blank=True)
    last_sync = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.provider}"

class PaymentMethod(models.Model):
    TYPE_CHOICES = [
        ('card', 'Credit/Debit Card'),
        ('bank_transfer', 'Bank Transfer'),
        ('mobile_money', 'Mobile Money'),
        ('crypto', 'Cryptocurrency'),
        ('cash', 'Cash on Delivery'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance', 'Under Maintenance'),
    ]
    
    name = models.CharField(max_length=200)
    payment_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    processing_fee = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    processing_fee_type = models.CharField(max_length=10, choices=[('percentage', 'Percentage'), ('fixed', 'Fixed')], default='percentage')
    minimum_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    maximum_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    supported_currencies = models.JSONField(default=list, blank=True)
    settings = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} - {self.get_payment_type_display()}"

class StoreInformation(models.Model):
    store_name = models.CharField(max_length=200)
    store_description = models.TextField()
    logo = models.ImageField(upload_to='store_logos/', null=True, blank=True)
    favicon = models.ImageField(upload_to='store_favicons/', null=True, blank=True)
    primary_color = models.CharField(max_length=7, default='#000000')
    secondary_color = models.CharField(max_length=7, default='#ffffff')
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default='Nigeria')
    postal_code = models.CharField(max_length=20)
    business_hours = models.JSONField(default=dict, blank=True)
    social_media = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Store Information'
    
    def __str__(self):
        return self.store_name

class ShippingZone(models.Model):
    name = models.CharField(max_length=200)
    countries = models.JSONField(default=list)
    states = models.JSONField(default=list)
    cities = models.JSONField(default=list)
    postal_codes = models.JSONField(default=list)
    shipping_methods = models.ManyToManyField('ShippingMethod', related_name='zones')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name

class ShippingMethod(models.Model):
    METHOD_CHOICES = [
        ('flat_rate', 'Flat Rate'),
        ('free_shipping', 'Free Shipping'),
        ('local_pickup', 'Local Pickup'),
        ('weight_based', 'Weight Based'),
        ('price_based', 'Price Based'),
    ]
    
    name = models.CharField(max_length=200)
    method_type = models.CharField(max_length=20, choices=METHOD_CHOICES)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    minimum_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    estimated_delivery_days = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.get_method_type_display()}"

class TaxRate(models.Model):
    name = models.CharField(max_length=200)
    rate = models.DecimalField(max_digits=5, decimal_places=2)
    country = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    is_compound = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.rate}%"

class ReferralProgram(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField()
    referrer_reward = models.DecimalField(max_digits=10, decimal_places=2)
    referee_reward = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_purchase = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name

class Referral(models.Model):
    referrer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='referrals_made')
    referee = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='referrals_received')
    program = models.ForeignKey(ReferralProgram, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('expired', 'Expired'),
    ], default='pending')
    referrer_reward_paid = models.BooleanField(default=False)
    referee_reward_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['referrer', 'referee']
    
    def __str__(self):
        return f"{self.referrer} → {self.referee}"

class StaffAccount(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('manager', 'Manager'),
        ('staff', 'Staff'),
        ('viewer', 'Viewer'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='staff')
    permissions = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    last_login = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

class Location(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default='Nigeria')
    postal_code = models.CharField(max_length=20)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    coordinates = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.city}"

class GeneralSetting(models.Model):
    SETTING_TYPES = [
        ('string', 'String'),
        ('number', 'Number'),
        ('boolean', 'Boolean'),
        ('json', 'JSON'),
    ]
    
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    setting_type = models.CharField(max_length=20, choices=SETTING_TYPES, default='string')
    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'General Settings'
    
    def __str__(self):
        return self.key

class SiteCustomisation(models.Model):
    theme_name = models.CharField(max_length=100, default='default')
    custom_css = models.TextField(blank=True)
    custom_js = models.TextField(blank=True)
    header_html = models.TextField(blank=True)
    footer_html = models.TextField(blank=True)
    meta_tags = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Site Customisations'
    
    def __str__(self):
        return f"Theme: {self.theme_name}"

class DisplayMessage(models.Model):
    MESSAGE_TYPES = [
        ('announcement', 'Announcement'),
        ('promotion', 'Promotion'),
        ('maintenance', 'Maintenance'),
        ('welcome', 'Welcome'),
        ('other', 'Other'),
    ]
    
    POSITION_CHOICES = [
        ('header', 'Header'),
        ('footer', 'Footer'),
        ('sidebar', 'Sidebar'),
        ('popup', 'Popup'),
        ('banner', 'Banner'),
    ]
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES)
    position = models.CharField(max_length=20, choices=POSITION_CHOICES)
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    priority = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['priority', '-created_at']
        verbose_name_plural = 'Display Messages'
    
    def __str__(self):
        return f"{self.title} - {self.get_position_display()}"

class Subscription(models.Model):
    PLAN_CHOICES = [
        ('basic', 'Basic'),
        ('professional', 'Professional'),
        ('enterprise', 'Enterprise'),
        ('custom', 'Custom'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('trial', 'Trial'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
        ('pending', 'Pending'),
    ]
    
    plan_name = models.CharField(max_length=50, choices=PLAN_CHOICES)
    custom_plan_name = models.CharField(max_length=100, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    billing_cycle = models.CharField(max_length=20, choices=[
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
    ])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    trial_end_date = models.DateTimeField(null=True, blank=True)
    features = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Subscriptions'
    
    def __str__(self):
        return f"{self.get_plan_name_display()} - {self.status}"

class BankDetail(models.Model):
    ACCOUNT_TYPES = [
        ('savings', 'Savings'),
        ('current', 'Current'),
        ('business', 'Business'),
    ]
    
    bank_name = models.CharField(max_length=200)
    account_name = models.CharField(max_length=200)
    account_number = models.CharField(max_length=20)
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES)
    swift_code = models.CharField(max_length=20, blank=True)
    routing_number = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Bank Details'
    
    def __str__(self):
        return f"{self.bank_name} - {self.account_number}"

class Domain(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('pending', 'Pending'),
        ('expired', 'Expired'),
        ('error', 'Error'),
    ]
    
    domain_name = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    ssl_certificate = models.BooleanField(default=False)
    dns_records = models.JSONField(default=dict, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Domains'
    
    def __str__(self):
        return self.domain_name

class APIKey(models.Model):
    PERMISSION_CHOICES = [
        ('read', 'Read Only'),
        ('write', 'Read & Write'),
        ('admin', 'Full Access'),
    ]
    
    name = models.CharField(max_length=200)
    key = models.CharField(max_length=64, unique=True)
    permissions = models.CharField(max_length=20, choices=PERMISSION_CHOICES, default='read')
    is_active = models.BooleanField(default=True)
    last_used = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'API Keys'
    
    def __str__(self):
        return f"{self.name} - {self.permissions}"

    def save(self, *args, **kwargs):
        if not self.key:
            import secrets
            self.key = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)

class SupportTicket(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    STATUS_CHOICES = [
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('waiting_customer', 'Waiting for Customer'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]
    
    id = models.AutoField(primary_key=True)
    ticket_number = models.CharField(max_length=20, unique=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='support_tickets')
    subject = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    category = models.CharField(max_length=100, blank=True)
    assigned_to = models.ForeignKey('StaffAccount', on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    is_featured = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Support Ticket'
        verbose_name_plural = 'Support Tickets'
    
    def save(self, *args, **kwargs):
        if not self.ticket_number:
            # Generate ticket number: TKT-YYYYMMDD-XXXX
            from datetime import datetime
            today = datetime.now().strftime('%Y%m%d')
            last_ticket = SupportTicket.objects.filter(
                ticket_number__startswith=f'TKT-{today}'
            ).order_by('-ticket_number').first()
            
            if last_ticket:
                last_number = int(last_ticket.ticket_number.split('-')[-1])
                new_number = last_number + 1
            else:
                new_number = 1
            
            self.ticket_number = f'TKT-{today}-{new_number:04d}'
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.ticket_number} - {self.subject}"
    
    @property
    def customer_name(self):
        return self.customer.full_name if self.customer.full_name else self.customer.email
    
    @property
    def is_urgent(self):
        return self.priority in ['high', 'urgent'] and self.status == 'new'
    
    @property
    def response_time(self):
        if self.status == 'resolved' and self.resolved_at:
            return self.resolved_at - self.created_at
        return timezone.now() - self.created_at


class SupportTicketReply(models.Model):
    id = models.AutoField(primary_key=True)
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='replies')
    staff_member = models.ForeignKey('StaffAccount', on_delete=models.SET_NULL, null=True, blank=True)
    message = models.TextField()
    is_internal = models.BooleanField(default=False, help_text="Internal note not visible to customer")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
        verbose_name = 'Support Ticket Reply'
        verbose_name_plural = 'Support Ticket Replies'
    
    def __str__(self):
        return f"Reply to {self.ticket.ticket_number} by {self.staff_member.username if self.staff_member else 'System'}"
