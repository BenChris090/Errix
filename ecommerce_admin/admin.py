from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib import messages
from django.db.models import Count, Sum, Avg
from django.utils import timezone
from datetime import timedelta
from .models import (
    Category, Product, Customer, Order, OrderItem, Analytics, Campaign, RecentImpact,
    FlashSale, Discount, Transaction, Expense, Integration, PaymentMethod, StoreInformation,
    ShippingZone, ShippingMethod, TaxRate, ReferralProgram, Referral, StaffAccount,
    Location, GeneralSetting, SiteCustomisation, DisplayMessage, Subscription,
    BankDetail, Domain, APIKey, Wishlist, WishlistItem, SaveForLater, SaveForLaterItem
)

# Custom Admin Site
class ErrixAdminSite(admin.AdminSite):
    site_header = "Errix Originals Admin"
    site_title = "Errix Originals Admin Portal"
    index_title = "Welcome to Errix Originals E-commerce Administration"
    
    def index(self, request, extra_context=None):
        """Custom admin index with dashboard stats"""
        extra_context = extra_context or {}
        
        # Get statistics
        now = timezone.now()
        last_30_days = now - timedelta(days=30)
        
        stats = {
            'total_products': Product.objects.count(),
            'active_products': Product.objects.filter(status='active').count(),
            'low_stock_products': Product.objects.filter(stock_quantity__lt=10).count(),
            'total_customers': Customer.objects.count(),
            'active_customers': Customer.objects.filter(is_active=True).count(),
            'total_orders': Order.objects.count(),
            'recent_orders': Order.objects.filter(created_at__gte=last_30_days).count(),
            'total_revenue': Order.objects.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
            'pending_orders': Order.objects.filter(status='pending').count(),
            'active_campaigns': Campaign.objects.filter(status='active').count(),
        }
        
        extra_context['stats'] = stats
        return super().index(request, extra_context)

# Register the custom admin site
admin_site = ErrixAdminSite(name='errix_admin')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description', 'created_at', 'product_count']
    search_fields = ['name', 'description']
    list_filter = ['created_at']
    ordering = ['name']
    
    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'category', 'price', 'status', 'stock_quantity', 'image_preview', 'created_at']
    list_filter = ['status', 'category', 'created_at']
    search_fields = ['name', 'description', 'id']
    list_editable = ['status', 'stock_quantity', 'price']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['activate_products', 'deactivate_products', 'restock_products']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'name', 'description', 'category', 'price')
        }),
        ('Status & Stock', {
            'fields': ('status', 'stock_quantity')
        }),
        ('Images', {
            'fields': ('image', 'image_url'),
            'description': 'Upload a new image or provide an image URL. Image upload takes precedence over URL.'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height: 50px; max-width: 50px; border-radius: 4px;" />', obj.image.url)
        elif obj.image_url:
            return format_html('<img src="{}" style="max-height: 50px; max-width: 50px; border-radius: 4px;" />', obj.image_url)
        return format_html('<span style="color: #999; font-style: italic;">No Image</span>')
    image_preview.short_description = 'Image Preview'
    
    @admin.action(description='Activate selected products')
    def activate_products(self, request, queryset):
        updated = queryset.update(status='active')
        self.message_user(request, f'{updated} products have been activated.')
    
    @admin.action(description='Deactivate selected products')
    def deactivate_products(self, request, queryset):
        updated = queryset.update(status='inactive')
        self.message_user(request, f'{updated} products have been deactivated.')
    
    @admin.action(description='Restock selected products (+10)')
    def restock_products(self, request, queryset):
        for product in queryset:
            product.stock_quantity += 10
            product.save()
        self.message_user(request, f'{queryset.count()} products have been restocked.')

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'email', 'phone', 'city', 'state', 'is_active', 'order_count', 'created_at']
    list_filter = ['is_active', 'city', 'state', 'country', 'created_at']
    search_fields = ['first_name', 'last_name', 'email', 'phone']
    list_editable = ['is_active']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['activate_customers', 'deactivate_customers']
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('user', 'first_name', 'last_name', 'email', 'phone')
        }),
        ('Address', {
            'fields': ('address', 'city', 'state', 'postal_code', 'country')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def order_count(self, obj):
        return obj.orders.count()
    order_count.short_description = 'Orders'
    
    @admin.action(description='Activate selected customers')
    def activate_customers(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} customers have been activated.')
    
    @admin.action(description='Deactivate selected customers')
    def deactivate_customers(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} customers have been deactivated.')

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['price']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_id', 'customer', 'total_amount', 'status', 'payment_status', 'payment_method', 'created_at']
    list_filter = ['status', 'payment_status', 'payment_method', 'created_at']
    search_fields = ['order_id', 'customer__first_name', 'customer__last_name', 'customer__email']
    list_editable = ['status', 'payment_status']
    ordering = ['-created_at']
    readonly_fields = ['order_id', 'created_at', 'updated_at']
    inlines = [OrderItemInline]
    
    actions = ['mark_as_processing', 'mark_as_shipped', 'mark_as_delivered']
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_id', 'customer', 'total_amount', 'status')
        }),
        ('Payment', {
            'fields': ('payment_status', 'payment_method')
        }),
        ('Shipping', {
            'fields': ('shipping_address', 'notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('customer')
    
    @admin.action(description='Mark selected orders as processing')
    def mark_as_processing(self, request, queryset):
        updated = queryset.update(status='processing')
        self.message_user(request, f'{updated} orders have been marked as processing.')
    
    @admin.action(description='Mark selected orders as shipped')
    def mark_as_shipped(self, request, queryset):
        updated = queryset.update(status='shipped')
        self.message_user(request, f'{updated} orders have been marked as shipped.')
    
    @admin.action(description='Mark selected orders as delivered')
    def mark_as_delivered(self, request, queryset):
        updated = queryset.update(status='delivered')
        self.message_user(request, f'{updated} orders have been marked as delivered.')

@admin.register(Analytics)
class AnalyticsAdmin(admin.ModelAdmin):
    list_display = ['page', 'action', 'visitor_id', 'ip_address', 'timestamp', 'referrer_preview']
    list_filter = ['action', 'page', 'timestamp']
    search_fields = ['page', 'action', 'visitor_id', 'ip_address']
    ordering = ['-timestamp']
    readonly_fields = ['timestamp']
    list_per_page = 100
    
    actions = ['export_analytics']
    
    fieldsets = (
        ('Activity Details', {
            'fields': ('page', 'action', 'visitor_id', 'timestamp')
        }),
        ('Technical Information', {
            'fields': ('user_agent', 'ip_address', 'referrer', 'session_id')
        }),
        ('Additional Data', {
            'fields': ('details',),
            'classes': ('collapse',)
        }),
    )
    
    def referrer_preview(self, obj):
        if obj.referrer:
            return format_html('<a href="{}" target="_blank">{}</a>', obj.referrer, obj.referrer[:50] + '...' if len(obj.referrer) > 50 else obj.referrer)
        return "Direct"
    referrer_preview.short_description = 'Referrer'
    
    def has_add_permission(self, request):
        return False  # Analytics should only be created by the system
    
    @admin.action(description='Export analytics data')
    def export_analytics(self, request, queryset):
        # This would typically export to CSV/Excel
        self.message_user(request, f'Analytics export feature coming soon!')

@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ['name', 'status', 'start_date', 'end_date', 'budget', 'spent_amount', 'budget_usage', 'created_at']
    list_filter = ['status', 'start_date', 'end_date', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['status', 'spent_amount']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['activate_campaigns', 'pause_campaigns', 'complete_campaigns']
    
    fieldsets = (
        ('Campaign Information', {
            'fields': ('name', 'description', 'status')
        }),
        ('Timeline', {
            'fields': ('start_date', 'end_date')
        }),
        ('Budget', {
            'fields': ('budget', 'spent_amount', 'target_audience')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def budget_usage(self, obj):
        if obj.budget > 0:
            try:
                # Convert to float to ensure we're working with numbers
                budget = float(obj.budget)
                spent = float(obj.spent_amount)
                percentage = (spent / budget) * 100
                color = 'green' if percentage <= 80 else 'orange' if percentage <= 100 else 'red'
                return mark_safe(f'<span style="color: {color};">{percentage:.1f}%</span>')
            except (TypeError, ValueError, ZeroDivisionError):
                return "N/A"
        return "N/A"
    budget_usage.short_description = 'Budget Usage'
    
    @admin.action(description='Activate selected campaigns')
    def activate_campaigns(self, request, queryset):
        updated = queryset.update(status='active')
        self.message_user(request, f'{updated} campaigns have been activated.')
    
    @admin.action(description='Pause selected campaigns')
    def pause_campaigns(self, request, queryset):
        updated = queryset.update(status='paused')
        self.message_user(request, f'{updated} campaigns have been paused.')
    
    @admin.action(description='Complete selected campaigns')
    def complete_campaigns(self, request, queryset):
        updated = queryset.update(status='completed')
        self.message_user(request, f'{updated} campaigns have been completed.')


@admin.register(RecentImpact)
class RecentImpactAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'client_name', 'impact_date', 'is_featured', 'image_preview', 'created_at']
    list_filter = ['category', 'impact_date', 'is_featured', 'created_at']
    search_fields = ['title', 'description', 'client_name']
    list_editable = ['is_featured', 'category']
    ordering = ['-impact_date', '-created_at']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Impact Details', {
            'fields': ('title', 'description', 'category', 'image')
        }),
        ('Client & Project Info', {
            'fields': ('client_name', 'project_value', 'impact_date')
        }),
        ('Metrics & Settings', {
            'fields': ('metrics', 'is_featured'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height: 50px; max-width: 50px; border-radius: 5px;" />', obj.image.url)
        return "No Image"
    image_preview.short_description = 'Image'
    
    actions = ['feature_impacts', 'unfeature_impacts']
    
    @admin.action(description='Feature selected impacts')
    def feature_impacts(self, request, queryset):
        updated = queryset.update(is_featured=True)
        self.message_user(request, f'{updated} impacts have been featured.')
    
    @admin.action(description='Unfeature selected impacts')
    def unfeature_impacts(self, request, queryset):
        updated = queryset.update(is_featured=False)
        self.message_user(request, f'{updated} impacts have been unfeatured.')


# Register all models with the custom admin site
admin_site.register(Category, CategoryAdmin)
admin_site.register(Product, ProductAdmin)
admin_site.register(Customer, CustomerAdmin)
admin_site.register(Order, OrderAdmin)
admin_site.register(Analytics, AnalyticsAdmin)
admin_site.register(Campaign, CampaignAdmin)
admin_site.register(RecentImpact, RecentImpactAdmin)

# New Admin Classes for Comprehensive Features

@admin.register(FlashSale)
class FlashSaleAdmin(admin.ModelAdmin):
    list_display = ['name', 'status', 'discount_percentage', 'start_time', 'end_time', 'current_uses', 'created_at']
    list_filter = ['status', 'start_time', 'end_time', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['status', 'discount_percentage']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at', 'current_uses']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'status')
        }),
        ('Timing', {
            'fields': ('start_time', 'end_time')
        }),
        ('Discount Settings', {
            'fields': ('discount_percentage', 'max_discount_amount', 'minimum_purchase')
        }),
        ('Usage Limits', {
            'fields': ('max_uses', 'current_uses')
        }),
        ('Products', {
            'fields': ('products',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'discount_type', 'discount_value', 'status', 'start_date', 'end_date', 'current_uses', 'created_at']
    list_filter = ['discount_type', 'status', 'start_date', 'end_date', 'created_at']
    search_fields = ['code', 'name', 'description']
    list_editable = ['status', 'discount_value']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at', 'current_uses']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'description', 'status')
        }),
        ('Discount Details', {
            'fields': ('discount_type', 'discount_value', 'maximum_discount', 'minimum_purchase')
        }),
        ('Timing', {
            'fields': ('start_date', 'end_date')
        }),
        ('Usage Limits', {
            'fields': ('max_uses', 'current_uses')
        }),
        ('Applicability', {
            'fields': ('applicable_products', 'applicable_categories')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'order', 'transaction_type', 'amount', 'currency', 'status', 'payment_method', 'transaction_date']
    list_filter = ['transaction_type', 'status', 'payment_method', 'transaction_date', 'created_at']
    search_fields = ['transaction_id', 'order__id']
    ordering = ['-transaction_date']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Transaction Details', {
            'fields': ('transaction_id', 'order', 'transaction_type', 'amount', 'currency', 'status')
        }),
        ('Payment Information', {
            'fields': ('payment_method', 'gateway_response')
        }),
        ('Timestamps', {
            'fields': ('transaction_date', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['title', 'amount', 'category', 'status', 'expense_date', 'approved_by', 'created_at']
    list_filter = ['category', 'status', 'expense_date', 'created_at']
    search_fields = ['title', 'description']
    list_editable = ['status', 'amount']
    ordering = ['-expense_date']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Expense Information', {
            'fields': ('title', 'description', 'amount', 'category', 'status')
        }),
        ('Details', {
            'fields': ('expense_date', 'receipt')
        }),
        ('Approval', {
            'fields': ('approved_by', 'approved_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Integration)
class IntegrationAdmin(admin.ModelAdmin):
    list_display = ['name', 'provider', 'status', 'last_sync', 'created_at']
    list_filter = ['provider', 'status', 'created_at']
    search_fields = ['name', 'provider']
    list_editable = ['status']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Integration Details', {
            'fields': ('name', 'provider', 'status')
        }),
        ('API Configuration', {
            'fields': ('api_key', 'api_secret', 'webhook_url')
        }),
        ('Settings & Status', {
            'fields': ('settings', 'last_sync', 'error_message')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ['name', 'payment_type', 'status', 'processing_fee', 'processing_fee_type', 'created_at']
    list_filter = ['payment_type', 'status', 'created_at']
    search_fields = ['name']
    list_editable = ['status', 'processing_fee', 'processing_fee_type']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Method Information', {
            'fields': ('name', 'payment_type', 'status')
        }),
        ('Fee Structure', {
            'fields': ('processing_fee', 'processing_fee_type')
        }),
        ('Limits', {
            'fields': ('minimum_amount', 'maximum_amount')
        }),
        ('Configuration', {
            'fields': ('supported_currencies', 'settings')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(StoreInformation)
class StoreInformationAdmin(admin.ModelAdmin):
    list_display = ['store_name', 'contact_email', 'contact_phone', 'city', 'country', 'created_at']
    search_fields = ['store_name', 'contact_email']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Store Details', {
            'fields': ('store_name', 'store_description', 'logo', 'favicon')
        }),
        ('Contact Information', {
            'fields': ('contact_email', 'contact_phone')
        }),
        ('Address', {
            'fields': ('address', 'city', 'state', 'country', 'postal_code')
        }),
        ('Customization', {
            'fields': ('primary_color', 'secondary_color')
        }),
        ('Additional Settings', {
            'fields': ('business_hours', 'social_media')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(ShippingZone)
class ShippingZoneAdmin(admin.ModelAdmin):
    list_display = ['name', 'countries_count', 'states_count', 'cities_count', 'created_at']
    search_fields = ['name']
    readonly_fields = ['created_at', 'updated_at']
    
    def countries_count(self, obj):
        return len(obj.countries)
    countries_count.short_description = 'Countries'
    
    def states_count(self, obj):
        return len(obj.states)
    states_count.short_description = 'States'
    
    def cities_count(self, obj):
        return len(obj.cities)
    cities_count.short_description = 'Cities'

@admin.register(ShippingMethod)
class ShippingMethodAdmin(admin.ModelAdmin):
    list_display = ['name', 'method_type', 'cost', 'minimum_order_amount', 'estimated_delivery_days', 'is_active']
    list_filter = ['method_type', 'is_active', 'created_at']
    search_fields = ['name']
    list_editable = ['cost', 'is_active']
    ordering = ['name']

@admin.register(TaxRate)
class TaxRateAdmin(admin.ModelAdmin):
    list_display = ['name', 'rate', 'country', 'state', 'city', 'is_compound', 'is_active']
    list_filter = ['country', 'is_compound', 'is_active', 'created_at']
    search_fields = ['name', 'country', 'state', 'city']
    list_editable = ['rate', 'is_active']
    ordering = ['country', 'state', 'city']

@admin.register(ReferralProgram)
class ReferralProgramAdmin(admin.ModelAdmin):
    list_display = ['name', 'referrer_reward', 'referee_reward', 'minimum_purchase', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name']
    list_editable = ['is_active']
    ordering = ['name']

@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ['referrer', 'referee', 'program', 'status', 'referrer_reward_paid', 'referee_reward_paid', 'created_at']
    list_filter = ['status', 'referrer_reward_paid', 'referee_reward_paid', 'created_at']
    search_fields = ['referrer__email', 'referee__email']
    ordering = ['-created_at']

@admin.register(StaffAccount)
class StaffAccountAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'is_active', 'last_login', 'created_at']
    list_filter = ['role', 'is_active', 'created_at']
    search_fields = ['user__username', 'user__email']
    list_editable = ['role', 'is_active']
    ordering = ['user__username']

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'state', 'country', 'phone', 'is_active', 'created_at']
    list_filter = ['city', 'state', 'country', 'is_active', 'created_at']
    search_fields = ['name', 'city', 'state']
    list_editable = ['is_active']
    ordering = ['name']

@admin.register(GeneralSetting)
class GeneralSettingAdmin(admin.ModelAdmin):
    list_display = ['key', 'setting_type', 'is_public', 'created_at']
    list_filter = ['setting_type', 'is_public', 'created_at']
    search_fields = ['key', 'description']
    ordering = ['key']

@admin.register(SiteCustomisation)
class SiteCustomisationAdmin(admin.ModelAdmin):
    list_display = ['theme_name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['theme_name']
    list_editable = ['is_active']

@admin.register(DisplayMessage)
class DisplayMessageAdmin(admin.ModelAdmin):
    list_display = ['title', 'message_type', 'position', 'priority', 'is_active', 'start_date', 'end_date']
    list_filter = ['message_type', 'position', 'is_active', 'created_at']
    search_fields = ['title', 'message']
    list_editable = ['is_active', 'priority']
    ordering = ['priority', '-created_at']

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['plan_name', 'custom_plan_name', 'price', 'billing_cycle', 'status', 'start_date', 'end_date']
    list_filter = ['plan_name', 'billing_cycle', 'status', 'created_at']
    search_fields = ['custom_plan_name']
    list_editable = ['status']
    ordering = ['-created_at']

@admin.register(BankDetail)
class BankDetailAdmin(admin.ModelAdmin):
    list_display = ['bank_name', 'account_name', 'account_number', 'account_type', 'is_active', 'is_primary']
    list_filter = ['bank_name', 'account_type', 'is_active', 'is_primary', 'created_at']
    search_fields = ['bank_name', 'account_name', 'account_number']
    list_editable = ['is_active', 'is_primary']
    ordering = ['bank_name']

@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ['domain_name', 'status', 'ssl_certificate', 'is_primary', 'created_at']
    list_filter = ['status', 'ssl_certificate', 'is_primary', 'created_at']
    search_fields = ['domain_name']
    list_editable = ['status', 'ssl_certificate', 'is_primary']
    ordering = ['domain_name']

@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display = ['name', 'permissions', 'is_active', 'last_used', 'expires_at', 'created_at']
    list_filter = ['permissions', 'is_active', 'created_at']
    search_fields = ['name']
    list_editable = ['permissions', 'is_active']
    ordering = ['-created_at']
    readonly_fields = ['key', 'created_at', 'updated_at']

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ['user', 'session_key', 'total_items', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'session_key']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    def total_items(self, obj):
        return obj.total_items
    total_items.short_description = 'Items'

@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ['wishlist', 'product', 'added_at']
    list_filter = ['added_at']
    search_fields = ['product__name', 'wishlist__user__username']
    readonly_fields = ['added_at']
    ordering = ['-added_at']

@admin.register(SaveForLater)
class SaveForLaterAdmin(admin.ModelAdmin):
    list_display = ['user', 'session_key', 'total_items', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'session_key']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    def total_items(self, obj):
        return obj.saveforlateritem_set.count()
    total_items.short_description = 'Items'

@admin.register(SaveForLaterItem)
class SaveForLaterItemAdmin(admin.ModelAdmin):
    list_display = ['save_for_later', 'product', 'quantity', 'added_at']
    list_filter = ['added_at']
    search_fields = ['product__name', 'save_for_later__user__username']
    readonly_fields = ['added_at']
    ordering = ['-added_at']

# Register all new models with the custom admin site
admin_site.register(FlashSale, FlashSaleAdmin)
admin_site.register(Discount, DiscountAdmin)
admin_site.register(Transaction, TransactionAdmin)
admin_site.register(Expense, ExpenseAdmin)
admin_site.register(Integration, IntegrationAdmin)
admin_site.register(PaymentMethod, PaymentMethodAdmin)
admin_site.register(StoreInformation, StoreInformationAdmin)
admin_site.register(ShippingZone, ShippingZoneAdmin)
admin_site.register(ShippingMethod, ShippingMethodAdmin)
admin_site.register(TaxRate, TaxRateAdmin)
admin_site.register(ReferralProgram, ReferralProgramAdmin)
admin_site.register(Referral, ReferralAdmin)
admin_site.register(StaffAccount, StaffAccountAdmin)
admin_site.register(Location, LocationAdmin)
admin_site.register(GeneralSetting, GeneralSettingAdmin)
admin_site.register(SiteCustomisation, SiteCustomisationAdmin)
admin_site.register(DisplayMessage, DisplayMessageAdmin)
admin_site.register(Subscription, SubscriptionAdmin)
admin_site.register(BankDetail, BankDetailAdmin)
admin_site.register(Domain, DomainAdmin)
admin_site.register(APIKey, APIKeyAdmin)
admin_site.register(Wishlist, WishlistAdmin)
admin_site.register(WishlistItem, WishlistItemAdmin)
admin_site.register(SaveForLater, SaveForLaterAdmin)
admin_site.register(SaveForLaterItem, SaveForLaterItemAdmin)

# Also register with the default admin site for compatibility
admin.site.site_header = "Errix Originals Admin"
admin.site.site_title = "Errix Originals Admin Portal"
admin.site.index_title = "Welcome to Errix Originals E-commerce Administration"
