from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
from django.urls import reverse
import requests
from django.db import models
from .models import Category, Product, Customer, Order, OrderItem, Analytics, Campaign, Cart, CartItem, Wishlist, WishlistItem, SaveForLater, SaveForLaterItem, PageView, UserSession, VisitorAnalytics, ProductAnalytics, CustomerBehavior, CustomerSegment, CustomerPreference, CustomerJourney, RecentImpact, Discount, FlashSale, Transaction, Expense, Integration, PaymentMethod, StoreInformation, ShippingZone, ShippingMethod, TaxRate, ReferralProgram, Referral, StaffAccount, Location, GeneralSetting, SiteCustomisation, DisplayMessage, Subscription, BankDetail, Domain, APIKey, SupportTicket, SupportTicketReply
from .forms import ProductForm, CustomerForm, OrderForm, CampaignForm, RecentImpactForm
from django.core.paginator import Paginator
from .monnify_utils import MonnifyPayment, generate_reference
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
import base64
import uuid


def index_page(request):
    """Main index page with products from database"""
    # Get active products
    products = Product.objects.filter(status='active').select_related('category').all()
    categories = Category.objects.all()
    
    # Get recent impacts for homepage display (any impacts, not just featured)
    featured_impacts = RecentImpact.objects.all().order_by('-impact_date')[:6]

    # Get cart count
    cart_count = 0

    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_count = cart.total_items

    context = {
        "products": products,
        "categories": categories,
        "featured_impacts": featured_impacts,
        "cart_count": cart_count,
    }
    
    return render(request, 'index.html', context)

def admin_login(request):
    """Custom admin login view"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            return redirect('custom_admin:dashboard')
        else:
            messages.error(request, 'Invalid credentials or insufficient permissions.')
    
    return render(request, 'ecommerce_admin/login.html')

@login_required
def admin_logout(request):
    """Admin logout view"""
    logout(request)
    return redirect('admin_login')

@login_required
def admin_dashboard(request):
    """Admin dashboard with statistics"""
    # Get basic stats from database
    total_products = Product.objects.count()
    total_customers = Customer.objects.count()
    total_orders = Order.objects.count()
    
    # Revenue calculations from database
    total_revenue = Order.objects.filter(status='completed').aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    # Active products (products with status 'active' or in stock)
    active_products = Product.objects.filter(
        Q(status='active') | Q(stock_quantity__gt=0)
    ).count()
    
        # Active customers (customers with recent activity - based on orders in last 30 days)
    active_customers = Customer.objects.filter(
        orders__created_at__gte=timezone.now() - timedelta(days=30)
    ).distinct().count()

    # Recent orders count (orders from last 30 days)
    recent_orders_count = Order.objects.filter(
        created_at__gte=timezone.now() - timedelta(days=30)
    ).count()
    
    # Pending orders count
    pending_orders = Order.objects.filter(status='pending').count()
    
    # Campaign stats from database
    active_campaigns = Campaign.objects.filter(status='active').count()
    
    # Girls empowered calculation (this could be from orders, donations, or specific tracking)
    girls_empowered = Order.objects.filter(
        status='completed'
    ).aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    # Convert revenue to approximate number of girls empowered (example: ₦1000 per girl)
    girls_empowered = int(girls_empowered / 1000) if girls_empowered > 0 else 0
    
    # Get recent orders for display
    recent_orders = Order.objects.select_related('customer').order_by('-created_at')[:5]
    
    # Get top products by order count
    top_products = Product.objects.annotate(
        order_count=Count('orderitem')
    ).order_by('-order_count')[:5]
    
    context = {
        'stats': {
            'total_products': total_products,
            'total_customers': total_customers,
            'total_orders': total_orders,
            'total_revenue': total_revenue,
            'active_products': active_products,
            'active_customers': active_customers,
            'recent_orders': recent_orders_count,
            'pending_orders': pending_orders,
            'active_campaigns': active_campaigns,
            'girls_empowered': girls_empowered,
        },
        'recent_orders': recent_orders,
        'top_products': top_products,
        'active_page': 'dashboard'
    }
    
    return render(request, 'ecommerce_admin/dashboard.html', context)

@login_required
def admin_products(request):
    """Products management - replicates admin-products.html"""
    products = Product.objects.select_related('category').all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query) |
            Q(id__icontains=search_query)
        )
    
    if category_filter:
        products = products.filter(category_id=category_filter)
    
    if status_filter:
        products = products.filter(status=status_filter)
    
    categories = Category.objects.all()
    
    context = {
        'products': products,
        'categories': categories,
        'active_page': 'products'
    }
    
    return render(request, 'ecommerce_admin/products.html', context)

@login_required
def admin_orders(request):
    """Orders management - replicates admin-orders.html"""
    orders = Order.objects.select_related('customer').prefetch_related('products').all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        orders = orders.filter(
            Q(order_id__icontains=search_query) |
            Q(customer__first_name__icontains=search_query) |
            Q(customer__last_name__icontains=search_query) |
            Q(customer__email__icontains=search_query)
        )
    
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Order statistics
    order_stats = {
        'total_orders': Order.objects.count(),
        'pending_orders': Order.objects.filter(status='pending').count(),
        'total_revenue': Order.objects.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
    }
    
    context = {
        'orders': orders,
        'order_stats': order_stats,
        'active_page': 'orders'
    }
    
    return render(request, 'ecommerce_admin/orders.html', context)

@login_required
def edit_order(request, order_id):
    """Get order data for editing"""
    try:
        order = get_object_or_404(Order, id=order_id)
        
        # Return order data as JSON
        order_data = {
            'id': order.id,
            'order_id': order.order_id,
            'customer_id': order.customer.id,
            'customer_name': order.customer.full_name,
            'customer_email': order.customer.email,
            'total_amount': float(order.total_amount),
            'status': order.status,
            'payment_status': order.payment_status,
            'payment_method': order.payment_method,
            'shipping_address': order.shipping_address,
            'notes': order.notes or '',
            'created_at': order.created_at.isoformat(),
            'updated_at': order.updated_at.isoformat(),
            'items': []
        }
        
        # Add order items
        for item in order.items.all():
            order_data['items'].append({
                'id': item.id,
                'product_id': item.product.id,
                'product_name': item.product.name,
                'quantity': item.quantity,
                'price': float(item.price),
                'subtotal': float(item.quantity * item.price)
            })
        
        return JsonResponse({
            'success': True,
            'order': order_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

@login_required
def update_order(request, order_id):
    """Update order data"""
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method'
        })
    
    try:
        order = get_object_or_404(Order, id=order_id)
        
        # Update order fields
        order.status = request.POST.get('status', order.status)
        order.payment_status = request.POST.get('payment_status', order.payment_status)
        order.payment_method = request.POST.get('payment_method', order.payment_method)
        order.shipping_address = request.POST.get('shipping_address', order.shipping_address)
        order.notes = request.POST.get('notes', order.notes)
        
        # Update order items if provided
        items_data = request.POST.get('items')
        if items_data:
            try:
                items = json.loads(items_data)
                for item_data in items:
                    item = order.items.get(id=item_data['id'])
                    if item:
                        item.quantity = int(item_data['quantity'])
                        item.price = float(item_data['price'])
                        item.save()
            except (json.JSONDecodeError, KeyError):
                pass
        
        # Recalculate total amount
        total = sum(item.quantity * item.price for item in order.items.all())
        order.total_amount = total
        
        # Save the order
        order.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Order updated successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

@login_required
def view_order(request, order_id):
    """View order details"""
    try:
        order = get_object_or_404(Order, id=order_id)
        
        context = {
            'order': order,
            'active_page': 'orders'
        }
        
        return render(request, 'ecommerce_admin/order_detail.html', context)
        
    except Exception as e:
        messages.error(request, f'Error loading order: {str(e)}')
        return redirect('custom_admin:orders')

@login_required
def admin_customers(request):
    """Customers management - replicates admin-customers.html"""
    customers = Customer.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        customers = customers.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    if status_filter:
        if status_filter == 'active':
            customers = customers.filter(is_active=True)
        elif status_filter == 'inactive':
            customers = customers.filter(is_active=False)
    
    # Calculate real customer statistics from database
    total_customers = Customer.objects.count()
    active_customers = Customer.objects.filter(is_active=True).count()
    
    # VIP customers (customers with orders above certain threshold)
    vip_threshold = 50000  # ₦50,000
    vip_customers = Customer.objects.filter(
        orders__total_amount__gte=vip_threshold
    ).distinct().count()
    
    # New customers this month
    from datetime import datetime
    current_month = timezone.now().month
    current_year = timezone.now().year
    new_customers_month = Customer.objects.filter(
        created_at__month=current_month,
        created_at__year=current_year
    ).count()
    
    # Customer segments for insights
    new_customers = Customer.objects.filter(
        created_at__gte=timezone.now() - timedelta(days=30)
    ).count()
    
    # Calculate percentage for new customers
    new_customers_percentage = (new_customers / total_customers * 100) if total_customers > 0 else 0
    
    # Get customer behavior data
    customer_orders = Customer.objects.annotate(
        order_count=Count('orders'),
        total_spent=Sum('orders__total_amount')
    ).order_by('-total_spent')[:10]
    
    context = {
        'customers': customers,
        'total_customers': total_customers,
        'active_customers': active_customers,
        'vip_customers': vip_customers,
        'new_customers_month': new_customers_month,
        'new_customers': new_customers,
        'new_customers_percentage': round(new_customers_percentage, 1),
        'customer_orders': customer_orders,
        'active_page': 'customers'
    }
    
    return render(request, 'ecommerce_admin/customers.html', context)

# Analytics Views
@login_required
def admin_analytics(request):
    """Analytics dashboard with real-time data"""
    try:
        # Get real-time data from database
        total_orders = Order.objects.count()
        total_revenue = Order.objects.filter(status='completed').aggregate(
            Sum('total_amount')
        )['total_amount__sum'] or 0
        total_customers = Customer.objects.count()
        
        # Get today's analytics with fallback
        today = timezone.now().date()
        try:
            today_analytics = VisitorAnalytics.objects.filter(date=today).first()
            if today_analytics:
                total_views = today_analytics.page_views
                unique_visitors = today_analytics.unique_visitors
                mobile_visitors = today_analytics.mobile_visitors
                desktop_visitors = today_analytics.desktop_visitors
            else:
                total_views = 0
                unique_visitors = 0
                mobile_visitors = 0
                desktop_visitors = 0
        except:
            # Fallback if VisitorAnalytics model doesn't exist
            total_views = 0
            unique_visitors = 0
            mobile_visitors = 0
            desktop_visitors = 0
        
        # Get recent orders
        recent_orders = Order.objects.select_related('customer').order_by('-created_at')[:5]
        
        # Get top products by order count (fallback if analytics don't exist)
        try:
            week_ago = timezone.now().date() - timedelta(days=7)
            top_products = ProductAnalytics.objects.filter(
                date__gte=week_ago
            ).values('product__name').annotate(
                total_views=Sum('views')
            ).order_by('-total_views')[:5]
        except:
            # Fallback: get top products by order count
            top_products = Product.objects.annotate(
                order_count=Count('orderitem')
            ).order_by('-order_count')[:5]
        
        # Get daily analytics for charts (last 30 days)
        try:
            thirty_days_ago = timezone.now().date() - timedelta(days=30)
            daily_analytics = VisitorAnalytics.objects.filter(
                date__gte=thirty_days_ago
            ).order_by('date')
            
            # Prepare chart data
            chart_labels = [analytics.date.strftime('%b %d') for analytics in daily_analytics]
            chart_visitors = [analytics.total_visitors for analytics in daily_analytics]
            chart_views = [analytics.page_views for analytics in daily_analytics]
        except:
            # Fallback: create dummy chart data
            chart_labels = []
            chart_visitors = []
            chart_views = []
        
        # Get top pages with fallback
        try:
            top_pages = PageView.objects.filter(
                timestamp__gte=timezone.now() - timedelta(days=7)
            ).values('page').annotate(
                views=Count('id')
            ).order_by('-views')[:10]
        except:
            # Fallback: get popular products instead
            top_pages = Product.objects.annotate(
                order_count=Count('orderitem')
            ).values('name').annotate(
                views=Count('orderitem')
            ).order_by('-views')[:10]
        
        context = {
            'total_orders': total_orders,
            'total_revenue': total_revenue,
            'total_customers': total_customers,
            'total_views': total_views,
            'unique_visitors': unique_visitors,
            'mobile_visitors': mobile_visitors,
            'desktop_visitors': desktop_visitors,
            'recent_orders': recent_orders,
            'top_products': top_products,
            'chart_labels': chart_labels,
            'chart_visitors': chart_visitors,
            'chart_views': chart_views,
            'top_pages': top_pages,
        }
        
        return render(request, 'ecommerce_admin/analytics.html', context)
        
    except Exception as e:
        print(f"Analytics error: {e}")
        # Fallback to basic data
        context = {
            'total_orders': Order.objects.count(),
            'total_revenue': 0,
            'total_customers': Customer.objects.count(),
            'total_views': 0,
            'unique_visitors': 0,
            'mobile_visitors': 0,
            'desktop_visitors': 0,
            'recent_orders': [],
            'top_products': [],
            'chart_labels': [],
            'chart_visitors': [],
            'chart_views': [],
            'top_pages': [],
        }
        return render(request, 'ecommerce_admin/analytics.html', context)


@csrf_exempt
@require_POST
def analytics_live_data(request):
    """API endpoint for real-time analytics updates"""
    try:
        # Get real-time metrics
        today = timezone.now().date()
        today_analytics = VisitorAnalytics.objects.filter(date=today).first()
        
        # Get current online users (sessions active in last 5 minutes)
        five_minutes_ago = timezone.now() - timedelta(minutes=5)
        online_users = UserSession.objects.filter(
            last_activity__gte=five_minutes_ago
        ).count()
        
        # Get recent page views
        recent_views = PageView.objects.filter(
            timestamp__gte=timezone.now() - timedelta(minutes=10)
        ).count()
        
        # Get top products today
        top_products_today = ProductAnalytics.objects.filter(
            date=today
        ).values('product__name').annotate(
            views=Sum('views')
        ).order_by('-views')[:5]
        
        data = {
            'online_users': online_users,
            'recent_views': recent_views,
            'today_visitors': today_analytics.total_visitors if today_analytics else 0,
            'today_views': today_analytics.page_views if today_analytics else 0,
            'top_products': list(top_products_today),
            'timestamp': timezone.now().isoformat(),
        }
        
        return JsonResponse(data)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_POST
def track_product_interaction(request):
    """Track product interactions (add to cart, wishlist, etc.)"""
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')
        interaction_type = data.get('type')  # 'view', 'add_to_cart', 'wishlist'
        
        if not product_id or not interaction_type:
            return JsonResponse({'error': 'Missing required data'}, status=400)
        
        product = get_object_or_404(Product, id=product_id)
        today = timezone.now().date()
        
        # Get or create product analytics for today
        analytics, created = ProductAnalytics.objects.get_or_create(
            product=product,
            date=today,
            defaults={
                'views': 0,
                'add_to_cart_count': 0,
                'wishlist_adds': 0
            }
        )
        
        # Update the appropriate counter
        if interaction_type == 'view':
            analytics.views += 1
        elif interaction_type == 'add_to_cart':
            analytics.add_to_cart_count += 1
        elif interaction_type == 'wishlist':
            analytics.wishlist_adds += 1
        
        analytics.save()
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_POST
def track_page_view(request):
    """Manual page view tracking (for AJAX calls)"""
    try:
        data = json.loads(request.body)
        page = data.get('page', request.path)
        
        # Create page view record
        PageView.objects.create(
            page=page,
            visitor_ip=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            session_id=request.session.session_key or 'anonymous',
            referrer=request.META.get('HTTP_REFERER', ''),
            is_mobile=request.META.get('HTTP_USER_AGENT', '').lower().find('mobile') > -1,
            is_bot=False
        )
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def admin_customer_habits(request):
    """Customer habits and behavioral analytics dashboard"""
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    try:
        # Get customer behavior insights
        total_behaviors = CustomerBehavior.objects.count()
        total_journeys = CustomerJourney.objects.count()
        
        # Device preferences with percentages
        device_preferences = CustomerBehavior.objects.values('device_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Calculate percentages for device preferences
        for device in device_preferences:
            device['percentage'] = round((device['count'] / total_behaviors * 100), 1) if total_behaviors > 0 else 0
        
        # Time preferences with percentages
        time_preferences = CustomerBehavior.objects.values('visit_time').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Calculate percentages for time preferences
        for time in time_preferences:
            time['percentage'] = round((time['count'] / total_behaviors * 100), 1) if total_behaviors > 0 else 0
        
        # Day preferences with percentages
        day_preferences = CustomerBehavior.objects.values('visit_day').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Calculate percentages for day preferences
        for day in day_preferences:
            day['percentage'] = round((day['count'] / total_behaviors * 100), 1) if total_behaviors > 0 else 0
        
        # Bounce rate analysis
        bounce_rate = CustomerBehavior.objects.filter(bounce_rate=True).count()
        total_sessions = CustomerBehavior.objects.count()
        bounce_percentage = (bounce_rate / total_sessions * 100) if total_sessions > 0 else 0
        
        # Customer journey analysis
        journey_stages = CustomerJourney.objects.values('current_stage').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Average pages per session
        avg_pages = CustomerBehavior.objects.aggregate(
            avg_pages=Avg('pages_visited')
        )['avg_pages'] or 0
        
        # Top performing time slots
        top_time_slots = CustomerBehavior.objects.values('visit_time').annotate(
            total_pages=Sum('pages_visited'),
            total_products=Sum('products_viewed'),
            avg_time=Avg('time_on_site')
        ).order_by('-total_pages')[:5]
        
        # Customer segments (basic)
        high_value_customers = Customer.objects.annotate(
            total_spent=Sum('orders__total_amount')
        ).filter(total_spent__gte=10000).count()
        
        frequent_visitors = CustomerBehavior.objects.values('session_id').annotate(
            visit_count=Count('id')
        ).filter(visit_count__gte=5).count()
        
        # Recent customer behaviors
        recent_behaviors = CustomerBehavior.objects.select_related('customer').order_by('-date')[:10]
        
        context = {
            'total_behaviors': total_behaviors,
            'total_journeys': total_journeys,
            'device_preferences': device_preferences,
            'time_preferences': time_preferences,
            'day_preferences': day_preferences,
            'bounce_percentage': round(bounce_percentage, 1),
            'journey_stages': journey_stages,
            'avg_pages': round(avg_pages, 1),
            'top_time_slots': top_time_slots,
            'high_value_customers': high_value_customers,
            'frequent_visitors': frequent_visitors,
            'recent_behaviors': recent_behaviors,
        }
        
        return render(request, 'ecommerce_admin/customer_habits.html', context)
        
    except Exception as e:
        print(f"Customer habits error: {e}")
        context = {
            'total_behaviors': 0,
            'total_journeys': 0,
            'device_preferences': [],
            'time_preferences': [],
            'day_preferences': [],
            'bounce_percentage': 0,
            'journey_stages': [],
            'avg_pages': 0,
            'top_time_slots': [],
            'high_value_customers': 0,
            'frequent_visitors': 0,
            'recent_behaviors': [],
        }
        return render(request, 'ecommerce_admin/customer_habits.html', context)

@login_required
def admin_campaigns(request):
    """Campaigns management - replicates admin-campaigns.html"""
    campaigns = Campaign.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        campaigns = campaigns.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if status_filter:
        campaigns = campaigns.filter(status=status_filter)
    
    # Calculate real campaign statistics from database
    active_campaigns = Campaign.objects.filter(status='active').count()
    
    # Get campaign performance data (if analytics exist)
    total_impressions = 0
    total_clicks = 0
    conversion_rate = 0
    
    # Calculate conversion rate from orders if campaign tracking exists
    if hasattr(Campaign, 'orders') or hasattr(Campaign, 'campaign_orders'):
        # This would need to be implemented based on your campaign tracking model
        pass
    
    # Get recent campaigns
    recent_campaigns = campaigns.order_by('-created_at')[:5]
    
    context = {
        'campaigns': campaigns,
        'active_campaigns': active_campaigns,
        'total_impressions': total_impressions,
        'total_clicks': total_clicks,
        'conversion_rate': conversion_rate,
        'recent_campaigns': recent_campaigns,
        'active_page': 'campaigns'
    }
    
    return render(request, 'ecommerce_admin/campaigns.html', context)

@login_required
def admin_discounts(request):
    """Discounts management"""
    discounts = Discount.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    type_filter = request.GET.get('type', '')
    
    if search_query:
        discounts = discounts.filter(
            Q(code__icontains=search_query) |
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if status_filter:
        discounts = discounts.filter(status=status_filter)
    
    if type_filter:
        discounts = discounts.filter(discount_type=type_filter)
    
    context = {
        'discounts': discounts,
        'active_page': 'discounts'
    }
    
    return render(request, 'ecommerce_admin/discounts.html', context)

# New Comprehensive Admin Views

@login_required
def admin_flash_sale(request):
    """Flash Sale management"""
    flash_sales = FlashSale.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        flash_sales = flash_sales.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if status_filter:
        flash_sales = flash_sales.filter(status=status_filter)
    
    context = {
        'flash_sales': flash_sales,
        'active_page': 'flash_sale'
    }
    
    return render(request, 'ecommerce_admin/flash_sale.html', context)

@login_required
def admin_transactions(request):
    """Transactions management"""
    transactions = Transaction.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    type_filter = request.GET.get('type', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        transactions = transactions.filter(
            Q(transaction_id__icontains=search_query) |
            Q(order__id__icontains=search_query)
        )
    
    if type_filter:
        transactions = transactions.filter(transaction_type=type_filter)
    
    if status_filter:
        transactions = transactions.filter(status=status_filter)
    
    context = {
        'transactions': transactions,
        'active_page': 'transactions'
    }
    
    return render(request, 'ecommerce_admin/transactions.html', context)

@login_required
def admin_expenses(request):
    """Expenses management"""
    expenses = Expense.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        expenses = expenses.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if category_filter:
        expenses = expenses.filter(category=category_filter)
    
    if status_filter:
        expenses = expenses.filter(status=status_filter)
    
    context = {
        'expenses': expenses,
        'active_page': 'expenses'
    }
    
    return render(request, 'ecommerce_admin/expenses.html', context)

@login_required
def admin_integrations(request):
    """Integrations management"""
    integrations = Integration.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    provider_filter = request.GET.get('provider', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        integrations = integrations.filter(
            Q(name__icontains=search_query) |
            Q(provider__icontains=search_query)
        )
    
    if provider_filter:
        integrations = integrations.filter(provider=provider_filter)
    
    if status_filter:
        integrations = integrations.filter(status=status_filter)
    
    context = {
        'integrations': integrations,
        'active_page': 'integrations'
    }
    
    return render(request, 'ecommerce_admin/integrations.html', context)

@login_required
def admin_payment_methods(request):
    """Payment Methods management"""
    payment_methods = PaymentMethod.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    type_filter = request.GET.get('type', '')
    status_filter = request.GET.get('status', '')
    
    if search_query:
        payment_methods = payment_methods.filter(
            Q(name__icontains=search_query)
        )
    
    if type_filter:
        payment_methods = payment_methods.filter(payment_type=type_filter)
    
    if status_filter:
        payment_methods = payment_methods.filter(status=status_filter)
    
    context = {
        'payment_methods': payment_methods,
        'active_page': 'payment_methods'
    }
    
    return render(request, 'ecommerce_admin/payment_methods.html', context)

@login_required
def create_payment_method(request):
    if request.method == 'POST':
        try:
            data = request.POST

            payment_method = PaymentMethod.objects.create(
                name='Monnify Payment Gateway',
                payment_type='all',
                status='active',
                processing_fee=Decimal('2.9'),
                processing_fee_type='percentage',
                minimum_amount=Decimal('100'),
                maximum_amount=Decimal('1000000'),
                supported_currencies=['NGN'],
                settings={
                    'gateway_name': 'monnify',
                    'api_key': data.get('api_key', ''),
                    'secret_key': data.get('api_secret', ''),
                    'contract_code': data.get('contract_code', ''),
                    'base_url': data.get('base_url', 'https://api.monnify.com'),
                    'domain': data.get('domain', '')
                }
            )

            return JsonResponse({
                'success': True,
                'message': 'Monnify payment method created successfully'
            })

        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
def get_payment_method(request, method_id):
    try:
        payment_method = PaymentMethod.objects.get(id=method_id)
        settings = payment_method.settings or {}

        return JsonResponse({
            'id': payment_method.id,
            'name': payment_method.name,
            'payment_type': payment_method.payment_type,
            'status': payment_method.status,
            'processing_fee': float(payment_method.processing_fee),
            'processing_fee_type': payment_method.processing_fee_type,
            'minimum_amount': float(payment_method.minimum_amount),
            'maximum_amount': float(payment_method.maximum_amount) if payment_method.maximum_amount else None,
            'supported_currencies': payment_method.supported_currencies or [],
            'gateway_name': settings.get('gateway_name', ''),
            'api_key': settings.get('api_key', ''),
            'api_secret': settings.get('secret_key', ''),
            'contract_code': settings.get('contract_code', ''),
            'base_url': settings.get('base_url', 'https://api.monnify.com'),
            'domain': settings.get('domain', '')
        })

    except PaymentMethod.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Payment method not found'})

@login_required
def update_payment_method(request, method_id):
    if request.method == 'POST':
        try:
            payment_method = PaymentMethod.objects.get(id=method_id)
            data = request.POST

            payment_method.name = 'Monnify Payment Gateway'
            payment_method.payment_type = 'all'
            payment_method.status = 'active'
            payment_method.processing_fee = Decimal('2.9')
            payment_method.processing_fee_type = 'percentage'
            payment_method.minimum_amount = Decimal('100')
            payment_method.maximum_amount = Decimal('1000000')
            payment_method.supported_currencies = ['NGN']

            current_settings = payment_method.settings or {}
            current_settings.update({
                'gateway_name': 'monnify',
                'api_key': data.get('api_key', ''),
                'secret_key': data.get('api_secret', ''),
                'contract_code': data.get('contract_code', ''),
                'base_url': data.get('base_url', 'https://api.monnify.com'),
                'domain': data.get('domain', '')
            })

            payment_method.settings = current_settings
            payment_method.save()

            return JsonResponse({
                'success': True,
                'message': 'Monnify payment method updated successfully'
            })

        except PaymentMethod.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Payment method not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def delete_payment_method(request, method_id):
    if request.method == 'POST':
        try:
            payment_method = PaymentMethod.objects.get(id=method_id)
            payment_method.delete()
            return JsonResponse({'success': True, 'message': 'Payment method deleted successfully'})
        except PaymentMethod.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Payment method not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def test_payment_method(request, method_id):
    """Test a payment method connection"""
    if request.method == 'POST':
        try:
            payment_method = PaymentMethod.objects.get(id=method_id)
            # This is a placeholder - you would implement actual gateway testing here
            # For now, just return success
            return JsonResponse({'success': True, 'message': 'Connection test successful (placeholder)'})
        except PaymentMethod.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Payment method not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def test_all_payment_methods(request):
    """Test all payment method connections"""
    if request.method == 'POST':
        try:
            payment_methods = PaymentMethod.objects.filter(status='active')
            # This is a placeholder - you would implement actual gateway testing here
            # For now, just return success
            return JsonResponse({'success': True, 'message': f'All {payment_methods.count()} payment methods tested successfully (placeholder)'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def toggle_payment_method_status(request, method_id):
    """Toggle payment method status between active and inactive"""
    if request.method == 'POST':
        try:
            payment_method = PaymentMethod.objects.get(id=method_id)
            payment_method.status = 'inactive' if payment_method.status == 'active' else 'active'
            payment_method.save()
            return JsonResponse({'success': True, 'message': f'Status changed to {payment_method.status}'})
        except PaymentMethod.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Payment method not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def admin_store_info(request):
    """Store Information management"""
    try:
        store_info = StoreInformation.objects.first()
    except StoreInformation.DoesNotExist:
        store_info = None
    
    context = {
        'store_info': store_info,
        'active_page': 'store_info'
    }
    
    return render(request, 'ecommerce_admin/store_info.html', context)

@login_required
def admin_shipping(request):
    """Shipping management"""
    shipping_zones = ShippingZone.objects.all()
    shipping_methods = ShippingMethod.objects.all()
    
    context = {
        'shipping_zones': shipping_zones,
        'shipping_methods': shipping_methods,
        'active_page': 'shipping'
    }
    
    return render(request, 'ecommerce_admin/shipping.html', context)

@login_required
def admin_taxes(request):
    """Taxes management"""
    tax_rates = TaxRate.objects.all()
    
    # Search and filtering
    search_query = request.GET.get('search', '')
    country_filter = request.GET.get('country', '')
    
    if search_query:
        tax_rates = tax_rates.filter(
            Q(name__icontains=search_query) |
            Q(country__icontains=search_query) |
            Q(state__icontains=search_query) |
            Q(city__icontains=search_query)
        )
    
    if country_filter:
        tax_rates = tax_rates.filter(country=country_filter)
    
    context = {
        'tax_rates': tax_rates,
        'active_page': 'taxes'
    }
    
    return render(request, 'ecommerce_admin/taxes.html', context)

@login_required
def admin_referrals(request):
    """Referrals management"""
    referral_programs = ReferralProgram.objects.all()
    referrals = Referral.objects.all()
    
    context = {
        'referral_programs': referral_programs,
        'referrals': referrals,
        'active_page': 'referrals'
    }
    
    return render(request, 'ecommerce_admin/referrals.html', context)

@login_required
def admin_staff_account(request):
    """Staff Account management"""
    staff_accounts = StaffAccount.objects.all()
    
    context = {
        'staff_accounts': staff_accounts,
        'active_page': 'staff_account'
    }
    
    return render(request, 'ecommerce_admin/staff_account.html', context)

@login_required
def admin_location(request):
    """Location management"""
    locations = Location.objects.all()
    
    context = {
        'locations': locations,
        'active_page': 'location'
    }
    
    return render(request, 'ecommerce_admin/location.html', context)

@login_required
def admin_general_settings(request):
    """General Settings management"""
    general_settings = GeneralSetting.objects.all()
    
    context = {
        'general_settings': general_settings,
        'active_page': 'general_settings'
    }
    
    return render(request, 'ecommerce_admin/general_settings.html', context)

@login_required
def admin_site_customisation(request):
    """Site Customisation management"""
    site_customisations = SiteCustomisation.objects.all()
    
    context = {
        'site_customisations': site_customisations,
        'active_page': 'site_customisation'
    }
    
    return render(request, 'ecommerce_admin/site_customisation.html', context)

@login_required
def admin_display_message(request):
    """Display Message management"""
    display_messages = DisplayMessage.objects.all()
    
    context = {
        'display_messages': display_messages,
        'active_page': 'display_message'
    }
    
    return render(request, 'ecommerce_admin/display_message.html', context)

@login_required
def admin_subscription(request):
    """Subscription management"""
    subscriptions = Subscription.objects.all()
    
    context = {
        'subscriptions': subscriptions,
        'active_page': 'subscription'
    }
    
    return render(request, 'ecommerce_admin/subscription.html', context)

@login_required
def admin_bank_details(request):
    """Bank Details management"""
    bank_details = BankDetail.objects.all()
    
    context = {
        'bank_details': bank_details,
        'active_page': 'bank_details'
    }
    
    return render(request, 'ecommerce_admin/bank_details.html', context)

@login_required
def admin_domains(request):
    """Domains management"""
    domains = Domain.objects.all()
    
    context = {
        'domains': domains,
        'active_page': 'domains'
    }
    
    return render(request, 'ecommerce_admin/domains.html', context)

@login_required
def admin_api_key(request):
    """API Key management"""
    api_keys = APIKey.objects.all()
    
    context = {
        'api_keys': api_keys,
        'active_page': 'api_key'
    }
    
    return render(request, 'ecommerce_admin/api_keys.html', context)

@login_required
def admin_security(request):
    """Security settings - replicates admin-security.html"""
    context = {
        'active_page': 'security'
    }
    return render(request, 'ecommerce_admin/security.html', context)

@login_required
def admin_email(request):
    """Email management - replicates admin-email.html"""
    context = {
        'active_page': 'email'
    }
    return render(request, 'ecommerce_admin/email.html', context)

# Helper functions
def get_time_ago(timestamp):
    """Convert timestamp to human-readable time ago"""
    now = timezone.now()
    diff = now - timestamp
    
    if diff.days > 0:
        return f"{diff.days} days ago"
    elif diff.seconds > 3600:
        hours = diff.seconds // 3600
        return f"{hours} hours ago"
    elif diff.seconds > 60:
        minutes = diff.seconds // 60
        return f"{minutes} minutes ago"
    else:
        return "Just now"

# Product Management Views
@login_required
def edit_product(request, product_id):
    """Get product data for editing"""
    try:
        product = get_object_or_404(Product, id=product_id)
        
        # Return product data as JSON
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'category': product.category.id if product.category else None,
            'status': product.status,
            'description': product.description or '',
            'stock_quantity': product.stock_quantity,
            'image_url': product.image.url if hasattr(product, 'image') and product.image else None,
            'images': [product.image.url] if hasattr(product, 'image') and product.image else [],
            'mainImageIndex': 0 if hasattr(product, 'image') and product.image else None,
        }
        
        return JsonResponse({
            'success': True,
            'product': product_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

@login_required
def update_product(request, product_id):
    """Update product data"""
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method'
        })
    
    try:
        product = get_object_or_404(Product, id=product_id)
        
        # Update product fields
        product.name = request.POST.get('name', product.name)
        product.price = request.POST.get('price', product.price)
        product.description = request.POST.get('description', product.description)
        product.status = request.POST.get('status', product.status)
        product.stock_quantity = int(request.POST.get('stock_quantity', product.stock_quantity))
        
        # Update category if provided
        category_id = request.POST.get('category')
        if category_id:
            try:
                category = Category.objects.get(id=category_id)
                product.category = category
            except Category.DoesNotExist:
                pass
        
        # Handle image uploads
        images = request.FILES.getlist('images')
        remove_all_images = request.POST.get('removeAllImages') == 'true'
        
        if remove_all_images:
            # Clear all existing images
            if product.image:
                product.image.delete(save=False)
            product.image = None
            # Also clear image_url if it exists
            product.image_url = ''
        elif images and len(images) > 0:
            # Handle new image uploads
            if len(images) == 1 and images[0].name == 'dummy.txt':
                # No new images uploaded, keep existing
                pass
            else:
                # Process new images - use the first image as the main image
                main_image = images[0]
                if product.image:
                    # Delete old image first
                    product.image.delete(save=False)
                
                # Save new image with proper filename
                filename = f"product_{product.id}_{main_image.name}"
                product.image.save(filename, main_image, save=False)
                
                # Clear image_url since we now have an uploaded image
                product.image_url = ''
        
        # Save the product
        product.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Product updated successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

@login_required
def view_product(request, product_id):
    """View product details"""
    try:
        product = get_object_or_404(Product, id=product_id)
        
        context = {
            'product': product,
            'active_page': 'products'
        }
        
        return render(request, 'ecommerce_admin/product_detail.html', context)
        
    except Exception as e:
        messages.error(request, f'Error loading product: {str(e)}')
        return redirect('custom_admin:products')

# Cart Views
def get_or_create_cart(request):
    """Get existing cart or create new one based on user/session"""
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        
        cart, created = Cart.objects.get_or_create(session_key=session_key, user=None)
    
    return cart

def add_to_cart(request):
    """Add product to cart via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            quantity = int(data.get('quantity', 1))
            
            product = get_object_or_404(Product, id=product_id)
            cart = get_or_create_cart(request)
            
            # Check if product already in cart
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={'quantity': quantity}
            )
            
            if not created:
                cart_item.quantity += quantity
                cart_item.save()
            
            return JsonResponse({
                'success': True,
                'message': f'{product.name} added to cart!',
                'cart_total_items': cart.total_items,
                'cart_total_price': cart.total_price
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def update_cart_item(request):
    """Update cart item quantity via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            item_id = data.get('item_id')
            quantity = int(data.get('quantity', 1))
            
            if quantity <= 0:
                # Remove item if quantity is 0 or negative
                cart_item = get_object_or_404(CartItem, id=item_id)
                cart = cart_item.cart
                cart_item.delete()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Item removed from cart',
                    'cart_total_items': cart.total_items,
                    'cart_total_price': cart.total_price
                })
            
            cart_item = get_object_or_404(CartItem, id=item_id)
            cart_item.quantity = quantity
            cart_item.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Cart updated successfully',
                'cart_total_items': cart_item.cart.total_items,
                'cart_total_price': cart_item.cart.total_price,
                'item_total_price': cart_item.total_price
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def remove_cart_item(request):
    """Remove item from cart via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            item_id = data.get('item_id')
            
            cart_item = get_object_or_404(CartItem, id=item_id)
            cart = cart_item.cart
            cart_item.delete()
            
            return JsonResponse({
                'success': True,
                'message': 'Item removed from cart',
                'cart_total_items': cart.total_items,
                'cart_total_price': cart.total_price
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def view_cart(request):
    """Display cart page"""
    cart = get_or_create_cart(request)
    cart_items = cart.items.select_related('product').all()
    
    context = {
        'cart': cart,
        'cart_items': cart_items,
        'total_items': cart.total_items,
        'total_price': cart.total_price
    }
    
    return render(request, 'cart.html', context)

def clear_cart(request):
    """Clear all items from cart via AJAX"""
    if request.method == 'POST':
        try:
            cart = get_or_create_cart(request)
            cart.items.all().delete()
            
            return JsonResponse({
                'success': True,
                'message': 'Cart cleared successfully',
                'cart_total_items': 0,
                'cart_total_price': 0
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def get_cart_count(request):
    """Get cart item count for header display"""
    try:
        cart = get_or_create_cart(request)
        return JsonResponse({
            'success': True,
            'cart_count': cart.total_items
        })
    except:
        return JsonResponse({
            'success': False,
            'cart_count': 0
        })

def get_cart_items(request):
    """Get cart items for display"""
    try:
        cart = get_or_create_cart(request)
        cart_items = cart.items.select_related('product').all()
        
        # Format cart items for frontend
        formatted_items = []
        for item in cart_items:
            formatted_items.append({
                'id': item.id,
                'product': {
                    'id': item.product.id,
                    'name': item.product.name,
                    'price': str(item.product.price),
                    'image': item.product.image.url if item.product.image else None
                },
                'quantity': item.quantity,
                'total_price': str(item.total_price)
            })
        
        return JsonResponse({
            'success': True,
            'cart_items': formatted_items,
            'total_price': float(cart.total_price),
            'total_items': cart.total_items
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)

def about_page(request):
    """Display about page"""
    return render(request, 'about.html')

def contact_page(request):
    """Display contact page"""
    return render(request, 'contact.html')

def projects_page(request):
    """Display projects page"""
    # Get recent impacts for projects page display
    featured_impacts = RecentImpact.objects.all().order_by('-impact_date')[:6]
    
    context = {
        'featured_impacts': featured_impacts,
    }
    
    return render(request, 'projects.html', context)

def donate_page(request):
    """Display donate page"""
    return render(request, 'donate.html')

# Wishlist Views
def get_or_create_wishlist(request):
    """Get existing wishlist or create new one based on user/session"""
    if request.user.is_authenticated:
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        
        wishlist, created = Wishlist.objects.get_or_create(session_key=session_key, user=None)
    
    return wishlist

def add_to_wishlist(request):
    """Add product to wishlist via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            
            product = get_object_or_404(Product, id=product_id)
            wishlist = get_or_create_wishlist(request)
            
            # Check if product already in wishlist
            wishlist_item, created = WishlistItem.objects.get_or_create(
                wishlist=wishlist,
                product=product
            )
            
            if created:
                return JsonResponse({
                    'success': True,
                    'message': f'{product.name} added to wishlist!',
                    'wishlist_total_items': wishlist.total_items
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': f'{product.name} is already in your wishlist!'
                })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def remove_from_wishlist(request):
    """Remove product from wishlist via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            
            product = get_object_or_404(Product, id=product_id)
            wishlist = get_or_create_wishlist(request)
            
            try:
                wishlist_item = WishlistItem.objects.get(wishlist=wishlist, product=product)
                wishlist_item.delete()
                
                return JsonResponse({
                    'success': True,
                    'message': f'{product.name} removed from wishlist!',
                    'wishlist_total_items': wishlist.total_items
                })
            except WishlistItem.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Product not found in wishlist!'
                })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def view_wishlist(request):
    """Display wishlist page"""
    wishlist = get_or_create_wishlist(request)
    wishlist_items = wishlist.items.select_related('product').all()
    
    context = {
        'wishlist': wishlist,
        'wishlist_items': wishlist_items,
        'total_items': wishlist.total_items
    }
    
    return render(request, 'wishlist.html', context)

# Save For Later Views
def get_or_create_save_for_later(request):
    """Get existing save for later or create new one based on user/session"""
    if request.user.is_authenticated:
        save_for_later, created = SaveForLater.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        
        save_for_later, created = SaveForLater.objects.get_or_create(session_key=session_key, user=None)
    
    return save_for_later

def save_for_later(request):
    """Move cart item to save for later via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            item_id = data.get('item_id')
            
            cart_item = get_object_or_404(CartItem, id=item_id)
            save_for_later = get_or_create_save_for_later(request)
            
            # Check if product already in save for later
            save_item, created = SaveForLaterItem.objects.get_or_create(
                save_for_later=save_for_later,
                product=cart_item.product,
                defaults={'quantity': cart_item.quantity}
            )
            
            if not created:
                save_item.quantity += cart_item.quantity
                save_item.save()
            
            # Remove from cart
            cart = cart_item.cart
            cart_item.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'{save_item.product.name} moved to Save for Later!',
                'cart_total_items': cart.total_items,
                'cart_total_price': cart.total_price,
                'save_for_later_total_items': save_for_later.items.count()
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def move_to_cart(request):
    """Move save for later item back to cart via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            item_id = data.get('item_id')
            
            save_item = get_object_or_404(SaveForLaterItem, id=item_id)
            cart = get_or_create_cart(request)
            
            # Check if product already in cart
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=save_item.product,
                defaults={'quantity': save_item.quantity}
            )
            
            if not created:
                cart_item.quantity += save_item.quantity
                cart_item.save()
            
            # Remove from save for later
            save_for_later = save_item.save_for_later
            save_item.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'{cart_item.product.name} moved to cart!',
                'cart_total_items': cart.total_items,
                'cart_total_price': cart.total_price,
                'save_for_later_total_items': save_for_later.items.count()
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def view_save_for_later(request):
    """Display save for later page"""
    save_for_later = get_or_create_save_for_later(request)
    save_items = save_for_later.items.select_related('product').all()
    
    context = {
        'save_for_later': save_for_later,
        'save_items': save_items,
        'total_items': save_for_later.items.count()
    }
    
    return render(request, 'save_for_later.html', context)

# Checkout Views
def checkout_page(request):
    """Display checkout page"""
    cart = get_or_create_cart(request)
    cart_items = cart.items.select_related('product').all()
    
    if not cart_items.exists():
        return redirect('cart_page')
    
    context = {
        'cart': cart,
        'cart_items': cart_items,
        'total_items': cart.total_items,
        'total_price': cart.total_price
    }
    
    return render(request, 'checkout.html', context)

def process_checkout(request):
    """Process checkout and create order"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            cart = get_or_create_cart(request)
            
            if not cart.items.exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Your cart is empty!'
                }, status=400)
            
            # Create customer (or get existing one)
            customer_data = data.get('customer', {})
            customer, created = Customer.objects.get_or_create(
                email=customer_data.get('email'),
                defaults={
                    'name': customer_data.get('name', ''),
                    'phone': customer_data.get('phone', ''),
                    'address': customer_data.get('address', ''),
                    'city': customer_data.get('city', ''),
                    'state': customer_data.get('state', ''),
                    'postal_code': customer_data.get('postal_code', '')
                }
            )
            
            # Create order
            order = Order.objects.create(
                customer=customer,
                total_amount=cart.total_price,
                status='pending',
                shipping_address=customer_data.get('address', ''),
                shipping_city=customer_data.get('city', ''),
                shipping_state=customer_data.get('state', ''),
                shipping_postal_code=customer_data.get('postal_code', ''),
                notes=data.get('notes', '')
            )
            
            # Create order items
            for cart_item in cart.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    quantity=cart_item.quantity,
                    price=cart_item.product.price
                )
            
            # Clear cart
            cart.items.all().delete()
            
            return JsonResponse({
                'success': True,
                'message': 'Order placed successfully!',
                'order_id': order.id,
                'redirect_url': reverse('order_confirmation', args=[order.id])
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error processing checkout: {str(e)}'
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=405)

def order_confirmation(request, order_id):
    """Display order confirmation page"""
    order = get_object_or_404(Order, id=order_id)
    order_items = order.items.select_related('product').all()
    
    context = {
        'order': order,
        'order_items': order_items
    }
    
    return render(request, 'order_confirmation.html', context)

def shop_page(request):
    """Display shop page with all products"""
    products = Product.objects.filter(status='active').select_related('category').all()
    categories = Category.objects.all()
    
    # Get search query
    search_query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    
    # Apply filters
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if category_filter:
        products = products.filter(category__name=category_filter)
    
    sort_by = request.GET.get('sort', 'newest')

    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'name':
        products = products.order_by('name')
    else:
        products = products.order_by('-created_at')  # newest

    
    # Get cart info for header
    cart = get_or_create_cart(request)
    
    # Get wishlist info for current user/session
    wishlist_products = set()
    if request.user.is_authenticated:
        # For logged-in users, check their wishlist
        try:
            wishlist = Wishlist.objects.get(user=request.user)
            wishlist_products = set(wishlist.items.values_list('product_id', flat=True))
        except Wishlist.DoesNotExist:
            pass
    else:
        # For anonymous users, check session-based wishlist
        session_key = request.session.session_key
        if session_key:
            try:
                wishlist = Wishlist.objects.get(session_key=session_key)
                wishlist_products = set(wishlist.items.values_list('product_id', flat=True))
            except Wishlist.DoesNotExist:
                pass

    paginator = Paginator(products, 12)  # 12 products per page
    page_number = request.GET.get('page')
    products = paginator.get_page(page_number)

    
    context = {
        'products': products,
        'categories': categories,
        'search_query': search_query,
        'category_filter': category_filter,
        'cart_count': cart.total_items,
        'wishlist_products': wishlist_products,
        'sort_by': sort_by,
        'active_page': 'shop'
    }
    
    return render(request, 'shop.html', context)


@login_required
def admin_recent_impact(request):
    """Recent Impact management - showcase your work and results"""
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    try:
        # Get all impacts
        impacts = RecentImpact.objects.all()
        
        # Search and filtering
        search_query = request.GET.get('search', '')
        category_filter = request.GET.get('category', '')
        featured_filter = request.GET.get('featured', '')
        
        if search_query:
            impacts = impacts.filter(
                Q(title__icontains=search_query) | 
                Q(description__icontains=search_query) |
                Q(client_name__icontains=search_query)
            )
        
        if category_filter:
            impacts = impacts.filter(category=category_filter)
        
        if featured_filter == 'featured':
            impacts = impacts.filter(is_featured=True)
        elif featured_filter == 'not_featured':
            impacts = impacts.filter(is_featured=False)
        
        # Get statistics
        total_impacts = impacts.count()
        featured_impacts = impacts.filter(is_featured=True).count()
        total_project_value = impacts.aggregate(
            total=Sum('project_value')
        )['total'] or 0
        
        # Get category breakdown
        category_breakdown = impacts.values('category').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Get recent impacts
        recent_impacts = impacts.order_by('-impact_date')[:5]
        
        context = {
            'impacts': impacts,
            'total_impacts': total_impacts,
            'featured_impacts': featured_impacts,
            'total_project_value': total_project_value,
            'category_breakdown': category_breakdown,
            'recent_impacts': recent_impacts,
            'search_query': search_query,
            'category_filter': category_filter,
            'featured_filter': featured_filter,
            'active_page': 'recent_impact'
        }
        
        return render(request, 'ecommerce_admin/recent_impact.html', context)
        
    except Exception as e:
        print(f"Recent impact error: {e}")
        context = {
            'impacts': [],
            'total_impacts': 0,
            'featured_impacts': 0,
            'total_project_value': 0,
            'category_breakdown': [],
            'recent_impacts': [],
            'search_query': '',
            'category_filter': '',
            'featured_filter': '',
            'active_page': 'recent_impact'
        }
        return render(request, 'ecommerce_admin/recent_impact.html', context)

@login_required
def add_impact(request):
    """Add new impact - showcase your work and achievements"""
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    if request.method == 'POST':
        form = RecentImpactForm(request.POST, request.FILES)
        if form.is_valid():
            impact = form.save(commit=False)
            
            # Handle metrics from the form
            metrics_json = request.POST.get('metrics_json', '{}')
            try:
                metrics = json.loads(metrics_json) if metrics_json else {}
                impact.metrics = metrics
            except json.JSONDecodeError:
                impact.metrics = {}
            
            impact.save()
            messages.success(request, f'Impact "{impact.title}" has been successfully added!')
            return redirect('custom_admin:recent_impact')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = RecentImpactForm()
    
    context = {
        'form': form,
        'active_page': 'recent_impact'
    }
    
    return render(request, 'ecommerce_admin/add_impact.html', context)

@login_required
def edit_impact(request, impact_id):
    """Edit existing impact"""
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    try:
        impact = get_object_or_404(RecentImpact, id=impact_id)
        
        if request.method == 'POST':
            form = RecentImpactForm(request.POST, request.FILES, instance=impact)
            if form.is_valid():
                impact = form.save(commit=False)
                
                # Handle metrics from the form
                metrics_json = request.POST.get('metrics_json', '{}')
                try:
                    metrics = json.loads(metrics_json) if metrics_json else {}
                    impact.metrics = metrics
                except json.JSONDecodeError:
                    impact.metrics = {}
                
                impact.save()
                messages.success(request, f'Impact "{impact.title}" has been successfully updated!')
                return redirect('custom_admin:recent_impact')
            else:
                messages.error(request, 'Please correct the errors below.')
        else:
            form = RecentImpactForm(instance=impact)
        
        context = {
            'form': form,
            'impact': impact,
            'active_page': 'recent_impact'
        }
        
        return render(request, 'ecommerce_admin/edit_impact.html', context)
        
    except RecentImpact.DoesNotExist:
        messages.error(request, 'Impact not found.')
        return redirect('custom_admin:recent_impact')

@login_required
def delete_impact(request, impact_id):
    """Delete impact"""
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    try:
        impact = get_object_or_404(RecentImpact, id=impact_id)
        title = impact.title
        impact.delete()
        messages.success(request, f'Impact "{title}" has been successfully deleted.')
    except RecentImpact.DoesNotExist:
        messages.error(request, 'Impact not found.')
    
    return redirect('custom_admin:recent_impact')

@login_required
def view_impact(request, impact_id):
    """View impact details"""
    if not request.user.is_authenticated:
        return redirect('admin_login')

    try:
        impact = get_object_or_404(RecentImpact, id=impact_id)

        context = {
            'impact': impact,
            'active_page': 'recent_impact'
        }

        return render(request, 'ecommerce_admin/view_impact.html', context)

    except RecentImpact.DoesNotExist:
        messages.error(request, 'Impact not found.')
        return redirect('custom_admin:recent_impact')

@login_required
def premium_recent_impact(request):
    """Premium Recent Impact management with AI analytics and advanced features"""
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    try:
        # Get all impacts
        impacts = RecentImpact.objects.all()
        
        # Search and filtering
        search_query = request.GET.get('search', '')
        category_filter = request.GET.get('category', '')
        featured_filter = request.GET.get('featured', '')
        
        if search_query:
            impacts = impacts.filter(
                Q(title__icontains=search_query) | 
                Q(description__icontains=search_query) |
                Q(client_name__icontains=search_query)
            )
        
        if category_filter:
            impacts = impacts.filter(category=category_filter)
        
        if featured_filter == 'featured':
            impacts = impacts.filter(is_featured=True)
        elif featured_filter == 'not_featured':
            impacts = impacts.filter(is_featured=False)
        
        # Get statistics
        total_impacts = impacts.count()
        featured_impacts = impacts.filter(is_featured=True).count()
        total_project_value = impacts.aggregate(
            total=Sum('project_value')
        )['total'] or 0
        
        # Get category breakdown
        category_breakdown = impacts.values('category').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Get recent impacts
        recent_impacts = impacts.order_by('-impact_date')[:5]
        
        context = {
            'impacts': impacts,
            'total_impacts': total_impacts,
            'featured_impacts': featured_impacts,
            'total_project_value': total_project_value,
            'category_breakdown': category_breakdown,
            'recent_impacts': recent_impacts,
            'search_query': search_query,
            'category_filter': category_filter,
            'featured_filter': featured_filter,
            'active_page': 'recent_impact'
        }
        
        return render(request, 'ecommerce_admin/recent_impact_premium.html', context)
        
    except Exception as e:
        print(f"Premium recent impact error: {e}")
        context = {
            'impacts': [],
            'total_impacts': 0,
            'featured_impacts': 0,
            'total_project_value': 0,
            'category_breakdown': [],
            'recent_impacts': [],
            'search_query': '',
            'category_filter': '',
            'featured_filter': '',
            'active_page': 'recent_impact'
        }
        return render(request, 'ecommerce_admin/recent_impact_premium.html', context)

# Staff Authentication Views
def staff_login(request):
    """Staff login view - separate from admin login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Authenticate staff user
        user = authenticate(request, username=username, password=password)
        
        if user is not None and user.is_active:
            # Check if user has staff permissions (you can customize this logic)
            if hasattr(user, 'staffaccount') or user.is_staff:
                login(request, user)
                return redirect('staff:dashboard')
            else:
                return render(request, 'ecommerce_admin/staff_login.html', {
                    'error_message': 'Access denied. Staff privileges required.'
                })
        else:
            return render(request, 'ecommerce_admin/staff_login.html', {
                'error_message': 'Invalid staff ID or password.'
            })
    
    return render(request, 'ecommerce_admin/staff_login.html')

@login_required
def staff_logout(request):
    """Staff logout view"""
    logout(request)
    return redirect('staff:login')

@login_required
def staff_dashboard(request):
    """Staff Dashboard - Stock, Support, and Order Management"""
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    # Get current date for today's calculations
    today = timezone.now().date()
    
    # Stock Management Data
    total_products = Product.objects.count()
    # Consider products with 10 or fewer items as low stock
    low_stock_products = Product.objects.filter(
        stock_quantity__lte=10
    ).order_by('stock_quantity')[:5]
    low_stock_count = Product.objects.filter(
        stock_quantity__lte=10
    ).count()
    
    # Customer Support Data (assuming SupportTicket model exists)
    try:
        from .models import SupportTicket
        new_tickets = SupportTicket.objects.filter(status='new').count()
        in_progress_tickets = SupportTicket.objects.filter(status='in_progress').count()
        resolved_tickets = SupportTicket.objects.filter(
            status='resolved',
            updated_at__date=today
        ).count()
        pending_support = new_tickets + in_progress_tickets
        
        recent_tickets = SupportTicket.objects.filter(
            status__in=['new', 'in_progress']
        ).order_by('-created_at')[:5]
    except:
        # If SupportTicket model doesn't exist yet
        new_tickets = 0
        in_progress_tickets = 0
        resolved_tickets = 0
        pending_support = 0
        recent_tickets = []
    
    # Order Management Data
    new_orders = Order.objects.filter(status='pending').count()
    processing_orders = Order.objects.filter(status='processing').count()
    shipped_orders = Order.objects.filter(
        status='shipped',
        updated_at__date=today
    ).count()
    pending_orders = new_orders + processing_orders
    
    recent_orders = Order.objects.filter(
        status__in=['pending', 'processing']
    ).order_by('-created_at')[:5]
    
    context = {
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'low_stock_count': low_stock_count,
        'new_tickets': new_tickets,
        'in_progress_tickets': in_progress_tickets,
        'resolved_tickets': resolved_tickets,
        'pending_support': pending_support,
        'recent_tickets': recent_tickets,
        'new_orders': new_orders,
        'processing_orders': processing_orders,
        'shipped_orders': shipped_orders,
        'pending_orders': pending_orders,
        'recent_orders': recent_orders,
    }
    
    return render(request, 'ecommerce_admin/staff_dashboard.html', context)

@login_required
def staff_products(request):
    """Staff products view for stock management"""
    products = Product.objects.all().order_by('name')
    categories = Category.objects.all().order_by('name')
    
    # Add stock status to products
    for product in products:
        if product.stock_quantity == 0:
            product.stock_status = 'out'
        elif product.stock_quantity <= 10:  # Consider 10 or fewer as low stock
            product.stock_status = 'low'
        else:
            product.stock_status = 'normal'
    
    context = {
        'products': products,
        'categories': categories,
    }
    
    return render(request, 'ecommerce_admin/staff_products.html', context)

@login_required
def staff_support_tickets(request):
    """Staff support tickets view for customer support"""
    try:
        from .models import SupportTicket
        tickets = SupportTicket.objects.all().order_by('-created_at')
        
        # Calculate stats
        new_tickets = SupportTicket.objects.filter(status='new').count()
        in_progress_tickets = SupportTicket.objects.filter(status='in_progress').count()
        resolved_tickets = SupportTicket.objects.filter(
            status='resolved',
            updated_at__date=timezone.now().date()
        ).count()
        
        # Calculate average response time (simplified)
        avg_response_time = 2.5  # This would be calculated from actual data
        
    except:
        # If SupportTicket model doesn't exist yet
        tickets = []
        new_tickets = 0
        in_progress_tickets = 0
        resolved_tickets = 0
        avg_response_time = 0
    
    context = {
        'tickets': tickets,
        'new_tickets': new_tickets,
        'in_progress_tickets': in_progress_tickets,
        'resolved_tickets': resolved_tickets,
        'avg_response_time': avg_response_time,
    }
    
    return render(request, 'ecommerce_admin/staff_support_tickets.html', context)

@login_required
def staff_ticket_detail(request, ticket_id):
    """Staff view for individual ticket details"""
    if not request.user.is_staff:
        messages.error(request, 'Access denied')
        return redirect('staff:login')
    
    try:
        ticket = SupportTicket.objects.get(id=ticket_id)
        replies = SupportTicketReply.objects.filter(ticket=ticket).order_by('created_at')
        
        return render(request, 'ecommerce_admin/staff_ticket_detail.html', {
            'ticket': ticket,
            'replies': replies
        })
    except SupportTicket.DoesNotExist:
        messages.error(request, 'Ticket not found')
        return redirect('staff:support_tickets')

@login_required
def staff_ticket_reply(request, ticket_id):
    """Staff reply to support ticket"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            ticket = SupportTicket.objects.get(id=ticket_id)
        except SupportTicket.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Ticket not found'})
        
        message = request.POST.get('message')
        is_internal = request.POST.get('is_internal') == 'true'
        
        if not message:
            return JsonResponse({'success': False, 'message': 'Message cannot be empty'})
        
        # Get or create staff account
        try:
            staff_account = StaffAccount.objects.get(user=request.user)
        except StaffAccount.DoesNotExist:
            # Create staff account if it doesn't exist
            staff_account = StaffAccount.objects.create(
                user=request.user,
                username=request.user.username,
                email=request.user.email,
                first_name=request.user.first_name,
                last_name=request.user.last_name,
                role='support'
            )
        
        # Create reply
        reply = SupportTicketReply.objects.create(
            ticket=ticket,
            staff_member=staff_account,
            message=message,
            is_internal=is_internal
        )
        
        # Update ticket status
        if not is_internal:
            ticket.status = 'in_progress'
            ticket.assigned_to = staff_account
            ticket.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Reply sent successfully!',
            'reply_id': reply.id
        })
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
def staff_ticket_update_status(request, ticket_id):
    """Update support ticket status"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            ticket = SupportTicket.objects.get(id=ticket_id)
        except SupportTicket.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Ticket not found'})
        
        new_status = request.POST.get('status')
        valid_statuses = ['new', 'in_progress', 'waiting_customer', 'resolved', 'closed']
        
        if new_status not in valid_statuses:
            return JsonResponse({'success': False, 'message': 'Invalid status'})
        
        # Get or create staff account
        try:
            staff_account = StaffAccount.objects.get(user=request.user)
        except StaffAccount.DoesNotExist:
            staff_account = StaffAccount.objects.create(
                user=request.user,
                username=request.user.username,
                email=request.user.email,
                first_name=request.user.first_name,
                last_name=request.user.last_name,
                role='support'
            )
        
        # Update ticket
        ticket.status = new_status
        if new_status == 'in_progress':
            ticket.assigned_to = staff_account
        elif new_status in ['resolved', 'closed']:
            ticket.resolved_at = timezone.now()
        
        ticket.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Ticket status updated to {new_status}!'
        })
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

# Customer Dashboard Views
def customer_register(request):
    """Customer registration page"""
    if request.method == 'POST':
        # Handle registration form submission
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match')
            return render(request, 'customer/register.html')
        
        if Customer.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered')
            return render(request, 'customer/register.html')
        
        # Create customer account
        try:
            # First create the User object
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Then create the Customer object linked to the User
            customer = Customer.objects.create(
                user=user,
                email=email,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                is_active=True
            )
            
            # Auto-login after registration
            user = authenticate(request, username=email, password=password)
            if user:
                login(request, user)
                messages.success(request, 'Registration successful! Welcome to Errix.')
                return redirect('customer:dashboard')
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
            return render(request, 'customer/register.html')
    
    return render(request, 'customer/register.html')

def customer_login(request):
    """Customer login page"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        user = authenticate(request, username=email, password=password)
        if user:
            # Check if customer profile exists, create if it doesn't
            try:
                customer = user.customer
            except Customer.DoesNotExist:
                customer = Customer.objects.create(
                    user=user,
                    email=user.email,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    is_active=True
                )
            
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name}!')
            return redirect('customer:dashboard')
        else:
            messages.error(request, 'Invalid email or password')
    
    return render(request, 'customer/login.html')

@login_required
def customer_dashboard(request):
    """Customer dashboard overview"""
    try:
        # Check if customer exists, if not create one
        try:
            customer = request.user.customer
        except Customer.DoesNotExist:
            # Create customer profile if it doesn't exist
            customer = Customer.objects.create(
                user=request.user,
                email=request.user.email,
                first_name=request.user.first_name,
                last_name=request.user.last_name,
                is_active=True
            )
        
        recent_orders = Order.objects.filter(customer=customer).order_by('-created_at')[:5]
        total_orders = Order.objects.filter(customer=customer).count()
        total_spent = Order.objects.filter(customer=customer, status='completed').aggregate(
            Sum('total_amount')
        )['total_amount__sum'] or 0
        
        # Get wishlist items
        try:
            wishlist = Wishlist.objects.get(user=request.user)
            wishlist_items = WishlistItem.objects.filter(wishlist=wishlist)[:4]
        except Wishlist.DoesNotExist:
            wishlist_items = []
        
        # Get cart count
        try:
            cart = Cart.objects.get(user=request.user)
            cart_count = cart.total_items
        except Cart.DoesNotExist:
            cart_count = 0
        
        # Get support tickets count
        support_tickets_count = SupportTicket.objects.filter(customer=customer).count()
        
        # Get recent impact stories
        recent_impacts = RecentImpact.objects.filter(is_featured=True)[:3]
        
        context = {
            'customer': customer,
            'recent_orders': recent_orders,
            'total_orders': total_orders,
            'total_spent': total_spent,
            'wishlist_items': wishlist_items,
            'recent_impacts': recent_impacts,
            'orders_count': total_orders,
            'wishlist_count': len(wishlist_items),
            'support_tickets_count': support_tickets_count,
            'cart_count': cart_count,
        }
        return render(request, 'customer/dashboard.html', context)
    except Exception as e:
        messages.error(request, f'Error loading dashboard: {str(e)}')
        # Always provide customer context even on error
        try:
            customer = request.user.customer
        except Customer.DoesNotExist:
            customer = Customer.objects.create(
                user=request.user,
                email=request.user.email,
                first_name=request.user.first_name,
                last_name=request.user.last_name,
                is_active=True
            )
        
        error_context = {
            'error': True,
            'customer': customer,
            'recent_orders': [],
            'total_orders': 0,
            'total_spent': 0,
            'wishlist_items': [],
            'recent_impacts': [],
            'orders_count': 0,
            'wishlist_count': 0,
            'support_tickets_count': 0,
            'cart_count': 0,
        }
        return render(request, 'customer/dashboard.html', error_context)

@login_required
def customer_profile(request):
    """Customer profile management"""
    try:
        customer = request.user.customer
    except Customer.DoesNotExist:
        # Create customer profile if it doesn't exist
        customer = Customer.objects.create(
            user=request.user,
            email=request.user.email,
            first_name=request.user.first_name,
            last_name=request.user.last_name,
            is_active=True
        )
    
    if request.method == 'POST':
        # Update profile information
        customer.first_name = request.POST.get('first_name', customer.first_name)
        customer.last_name = request.POST.get('last_name', customer.last_name)
        customer.phone = request.POST.get('phone', customer.phone)
        customer.address = request.POST.get('address', customer.address)
        customer.city = request.POST.get('city', customer.city)
        customer.state = request.POST.get('state', customer.state)
        customer.postal_code = request.POST.get('postal_code', customer.postal_code)
        customer.country = request.POST.get('country', customer.country)
        
        try:
            customer.save()
            messages.success(request, 'Profile updated successfully!')
        except Exception as e:
            messages.error(request, f'Failed to update profile: {str(e)}')
    
    # Get cart count for the user
    try:
        cart = Cart.objects.get(user=request.user)
        cart_count = cart.total_items
    except Cart.DoesNotExist:
        cart_count = 0
    
    # Get orders count and total spent for profile stats
    orders_count = Order.objects.filter(customer=customer).count()
    total_spent = Order.objects.filter(customer=customer, status='completed').aggregate(
        Sum('total_amount')
    )['total_amount__sum'] or 0
    
    return render(request, 'customer/profile.html', {
        'customer': customer,
        'cart_count': cart_count,
        'orders_count': orders_count,
        'total_spent': total_spent
    })

@login_required
def customer_orders(request):
    """Customer order history"""
    try:
        customer = request.user.customer
    except Customer.DoesNotExist:
        # Create customer profile if it doesn't exist
        customer = Customer.objects.create(
            user=request.user,
            email=request.user.email,
            first_name=request.user.first_name,
            last_name=request.user.last_name,
            is_active=True
        )
    orders = Order.objects.filter(customer=customer).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get cart count for the user
    try:
        cart = Cart.objects.get(user=request.user)
        cart_count = cart.total_items
    except Cart.DoesNotExist:
        cart_count = 0
    
    return render(request, 'customer/orders.html', {
        'page_obj': page_obj,
        'orders': page_obj,
        'cart_count': cart_count
    })

@login_required
def customer_order_detail(request, order_id):
    """Customer order detail view"""
    try:
        customer = request.user.customer
    except Customer.DoesNotExist:
        # Create customer profile if it doesn't exist
        customer = Customer.objects.create(
            user=request.user,
            email=request.user.email,
            first_name=request.user.first_name,
            last_name=request.user.last_name,
            is_active=True
        )
    
    try:
        order = Order.objects.get(id=order_id, customer=customer)
        # Get cart count for the user
        try:
            cart = Cart.objects.get(user=request.user)
            cart_count = cart.total_items
        except Cart.DoesNotExist:
            cart_count = 0
        
        return render(request, 'customer/order_detail.html', {
            'order': order,
            'cart_count': cart_count
        })
    except Order.DoesNotExist:
        messages.error(request, 'Order not found')
        return redirect('customer:orders')

@login_required
def customer_wishlist(request):
    """Customer wishlist management"""
    try:
        wishlist = Wishlist.objects.get(user=request.user)
        wishlist_items = WishlistItem.objects.filter(wishlist=wishlist)
    except Wishlist.DoesNotExist:
        wishlist = None
        wishlist_items = []
    
    # Get cart count for the user
    try:
        cart = Cart.objects.get(user=request.user)
        cart_count = cart.total_items
    except Cart.DoesNotExist:
        cart_count = 0
    
    # Get categories for filtering
    categories = Category.objects.all()
    
    if request.method == 'POST':
        action = request.POST.get('action')
        product_id = request.POST.get('product_id')
        
        if action == 'remove' and product_id:
            try:
                item = WishlistItem.objects.get(
                    wishlist=wishlist,
                    product_id=product_id
                )
                item.delete()
                messages.success(request, 'Item removed from wishlist')
            except WishlistItem.DoesNotExist:
                messages.error(request, 'Item not found in wishlist')
        
        elif action == 'add_to_cart' and product_id:
            try:
                product = Product.objects.get(id=product_id)
                # Add to cart logic here
                messages.success(request, f'{product.name} added to cart')
            except Product.DoesNotExist:
                messages.error(request, 'Product not found')
    
    return render(request, 'customer/wishlist.html', {
        'wishlist_items': wishlist_items,
        'cart_count': cart_count,
        'categories': categories
    })

@login_required
def customer_logout(request):
    """Customer logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully')
    return redirect('customer:login')

@login_required
def customer_support(request):
    """Customer support center"""
    try:
        customer = request.user.customer
    except Customer.DoesNotExist:
        # Create customer profile if it doesn't exist
        customer = Customer.objects.create(
            user=request.user,
            email=request.user.email,
            first_name=request.user.first_name,
            last_name=request.user.last_name,
            is_active=True
        )
    
    # Get customer's support tickets
    tickets = SupportTicket.objects.filter(customer=customer).order_by('-created_at')
    
    # Get customer's orders for reference
    orders = Order.objects.filter(customer=customer).order_by('-created_at')[:10]
    
    # Get cart count for the user
    try:
        cart = Cart.objects.get(user=request.user)
        cart_count = cart.total_items
    except Cart.DoesNotExist:
        cart_count = 0
    
    return render(request, 'customer/support.html', {
        'tickets': tickets,
        'orders': orders,
        'customer': customer,
        'cart_count': cart_count
    })

@login_required
def customer_create_ticket(request):
    """Create new support ticket"""
    if request.method == 'POST':
        try:
            customer = request.user.customer
        except Customer.DoesNotExist:
            # Create customer profile if it doesn't exist
            customer = Customer.objects.create(
                user=request.user,
                email=request.user.email,
                first_name=request.user.first_name,
                last_name=request.user.last_name,
                is_active=True
            )
        
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        category = request.POST.get('category')
        priority = request.POST.get('priority')
        order_id = request.POST.get('order')
        
        if not all([subject, message, category, priority]):
            return JsonResponse({
                'success': False,
                'message': 'Please fill in all required fields'
            })
        
        # Create the ticket
        ticket = SupportTicket.objects.create(
            customer=customer,
            subject=subject,
            message=message,
            category=category,
            priority=priority,
            status='new'
        )
        
        # Link to order if provided
        if order_id:
            try:
                order = Order.objects.get(id=order_id, customer=customer)
                # You might want to add an order field to SupportTicket model
                # For now, we'll just note it in the message
                ticket.message += f"\n\nRelated Order: #{order.id}"
                ticket.save()
            except Order.DoesNotExist:
                pass
        
        return JsonResponse({
            'success': True,
            'message': 'Support ticket created successfully!',
            'ticket_id': ticket.id,
            'ticket_number': ticket.ticket_number
        })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })

@login_required
def customer_ticket_detail(request, ticket_id):
    """View support ticket details"""
    try:
        customer = request.user.customer
    except Customer.DoesNotExist:
        messages.error(request, 'Customer profile not found')
        return redirect('customer:support')
    
    try:
        ticket = SupportTicket.objects.get(id=ticket_id, customer=customer)
        replies = SupportTicketReply.objects.filter(ticket=ticket, is_internal=False).order_by('created_at')
        
        # Get cart count for the user
        try:
            cart = Cart.objects.get(user=request.user)
            cart_count = cart.total_items
        except Cart.DoesNotExist:
            cart_count = 0
        
        return render(request, 'customer/ticket_detail.html', {
            'ticket': ticket,
            'replies': replies,
            'cart_count': cart_count
        })
    except SupportTicket.DoesNotExist:
        messages.error(request, 'Ticket not found')
        return redirect('customer:support')

@login_required
def customer_ticket_reply(request, ticket_id):
    """Add reply to support ticket"""
    if request.method == 'POST':
        try:
            customer = request.user.customer
        except Customer.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Customer profile not found'
            })
        
        try:
            ticket = SupportTicket.objects.get(id=ticket_id, customer=customer)
        except SupportTicket.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Ticket not found'
            })
        
        message = request.POST.get('message')
        if not message:
            return JsonResponse({
                'success': False,
                'message': 'Message cannot be empty'
            })
        
        # Create reply
        reply = SupportTicketReply.objects.create(
            ticket=ticket,
            message=message
        )
        
        # Update ticket status to waiting for staff
        ticket.status = 'waiting_customer'
        ticket.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Reply sent successfully!',
            'reply_id': reply.id
        })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })

@login_required
def customer_ticket_reopen(request, ticket_id):
    """Reopen a closed support ticket"""
    if request.method == 'POST':
        try:
            customer = request.user.customer
        except Customer.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Customer profile not found'
            })
        
        try:
            ticket = SupportTicket.objects.get(id=ticket_id, customer=customer)
        except SupportTicket.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Ticket not found'
            })
        
        # Update ticket status to new
        ticket.status = 'new'
        ticket.resolved_at = None
        ticket.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Ticket reopened successfully!'
        })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })

@login_required
def customer_ticket_close(request, ticket_id):
    """Close/resolve a support ticket"""
    if request.method == 'POST':
        try:
            customer = request.user.customer
        except Customer.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Customer profile not found'
            })
        
        try:
            ticket = SupportTicket.objects.get(id=ticket_id, customer=customer)
        except SupportTicket.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Ticket not found'
            })
        
        # Update ticket status to resolved
        ticket.status = 'resolved'
        ticket.resolved_at = timezone.now()
        ticket.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Ticket marked as resolved successfully!'
        })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


def get_monnify_token():
    auth_str = f"{settings.MONNIFY_API_KEY}:{settings.MONNIFY_SECRET_KEY}"
    encoded_auth = base64.b64encode(auth_str.encode()).decode()
    
    headers = {
        "Authorization": f"Basic {encoded_auth}",
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        "https://sandbox.monnify.com/api/v1/auth/login",
        headers=headers
    )
    data = response.json()
    return data.get("responseBody", {}).get("accessToken")


def calculate_shipping(city, state):
    city = city.lower()
    state = state.lower()

    abuja = ["abuja", "fct"]

    lagos = ["lagos"]

    major_cities = [
        "port harcourt",
        "ibadan",
        "kano",
        "enugu"
    ]

    if any(abuja_city in city for abuja_city in abuja) or any(abuja_state in state for abuja_state in abuja):
        return 6000

    elif any(lagos_city in city for lagos_city in lagos) or any(lagos_state in state for lagos_state in lagos):
        return 10000

    elif city in major_cities or state in major_cities:
        return 11000

    else:
        return 15000

@api_view(["POST"])
def initialize_monnify_payment(request):
    user = request.user

    if not user.is_authenticated:
        return Response({"success": False, "message": "Authentication required"}, status=401)

    # 1️⃣ Get cart
    cart = Cart.objects.filter(user=request.user).first()

    if not cart:
        return Response(
            {"success": False, "message": "No active cart found"},
            status=400
        )

    cart_items = CartItem.objects.filter(cart=cart)

    if not cart_items.exists():
        return Response(
            {"success": False, "message": "Cart is empty"},
            status=400
        )

    # 2️⃣ Calculate total
    # total_amount = sum(
    #     item.product.price * item.quantity
    #     for item in cart_items
    # )

    
    # 3️⃣ Extract customer info
    data = request.data
    customer_data = data.get("customer", {})

    customer, created = Customer.objects.get_or_create(
        email=customer_data["email"],
        defaults={
            "full_name": customer_data["name"],
            "phone": customer_data["phone"],
            "address": customer_data["address"],
            "city": customer_data["city"],
            "state": customer_data["state"],
            "postal_code": customer_data["postal_code"],
        }
    )
    shipping_address = data.get("address", "") 
    notes = data.get("notes", "")
    city = customer_data.get("city", "")
    state = customer_data.get("state", "")

    total_amount = sum(item.total_price for item in cart_items)

    shipping_fee = calculate_shipping(city, state)

    if total_amount < 100000:
        total_amount += shipping_fee  # shipping

    amount_kobo = int(total_amount)

    customer_name = customer.full_name
    email = customer.email
    phone = customer.phone

    if not all([customer_name, email, phone]):
        return Response({"success": False, "message": "Customer data missing"}, status=400)

    # 4️⃣ Generate reference
    reference = f"ORD-{uuid.uuid4().hex[:10].upper()}"

    # 5️⃣ Get Monnify token
    token = get_monnify_token()

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    payload = {
        "amount": amount_kobo,
        "currencyCode": "NGN",
        "paymentReference": reference,
        "contractCode": settings.MONNIFY_CONTRACT_CODE,
        "customerName": customer_name,
        "customerEmail": email,
        "customerMobileNumber": phone,
        "redirectUrl": settings.MONNIFY_REDIRECT_URL,
        "paymentDescription": "Errix Originals Order Payment"
    }

    response = requests.post(
        "https://api.monnify.com/api/v1/merchant/transactions/init-transaction",
        json=payload,
        headers=headers,
        timeout=30
    )

    res_data = response.json()

    if not res_data.get("requestSuccessful"):
        return Response({
            "success": False,
            "message": res_data.get("responseMessage", "Payment initialization failed")
        }, status=400)

    # 6️⃣ Save pending order / transaction here
    order = Order.objects.create(
        customer=customer,                      # Customer instance
        total_amount=total_amount,              # Decimal, NAIRA (not kobo)
        shipping_address=shipping_address,
        payment_method="monnify", 
        payment_status="pending",
        notes=notes,
        payment_reference=reference
    )

    order.payment_status = "paid"
    order.status = "processing"
    order.save() 



    return Response({
        "success": True,
        "checkout_url": res_data["responseBody"]["checkoutUrl"],
        "reference": reference
    })


def monnify_payment_callback(request):

    reference = request.GET.get("paymentReference")
    token = get_monnify_token()

    url = f"https://api.monnify.com/api/v2/transactions/{reference}"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    response = requests.get(url, headers=headers)
    data = response.json()

    payment_status = data.get("responseBody", {}).get("paymentStatus")

    if payment_status == "PAID":
        order = Order.objects.filter(payment_reference=reference).first()

        if order:
            order.payment_status = "paid"
            order.status = "processing"
            order.save()

        return render(request, "order_confirmation.html", {
            "order": order,
            "order_items": order.items.all(),
            "success": True
        })

    return render(request, "order_confirmation.html", {
        "success": False
    })


def verify_monnify_payment(request, paymentReference):
    try:
        monnify = MonnifyPayment()
        result = monnify.verify_transaction(paymentReference)

        body = result.get("responseBody", {})
        status = body.get("paymentStatus", "PENDING")

        # Optionally, update your transaction record if exists
        transaction = None
        from .models import Transaction
        try:
            transaction = Transaction.objects.get(transaction_id=paymentReference)
            transaction.status = "success" if status == "PAID" else status.lower()
            transaction.gateway_response = result
            transaction.save()
        except Transaction.DoesNotExist:
            pass  # Transaction not yet created, can create later

        return JsonResponse({
            "success": status == "PAID",
            "status": status,
            "transaction": transaction.transaction_id if transaction else None,
            "gateway_response": body
        })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)


def debug_payment_methods(request):
    """Debug function to check PaymentMethod records"""
    try:
        payment_methods = PaymentMethod.objects.all()
        debug_info = []
        
        for method in payment_methods:
            debug_info.append({
                'id': method.id,
                'name': method.name,
                'status': method.status,
                'payment_type': method.payment_type,
                'settings': method.settings,
                'has_api_key': bool(method.settings.get('api_key') if method.settings else False),
                'has_api_secret': bool(method.settings.get('api_secret') if method.settings else False),
                'gateway_name': method.settings.get('gateway_name') if method.settings else None
            })
        
        return JsonResponse({
            'success': True,
            'payment_methods': debug_info
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
