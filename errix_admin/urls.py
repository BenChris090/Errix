"""
URL configuration for errix_admin project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from ecommerce_admin import views
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    # Main website pages
    path('', views.index_page, name='index'),
    path('index.html', views.index_page, name='index_html'),
    path('shop.html', views.shop_page, name='shop_page'),
    path('products.html', TemplateView.as_view(template_name='products.html'), name='products_page'),
    path('cart.html', views.view_cart, name='cart_page'),
    # path('checkout.html', TemplateView.as_view(template_name='checkout.html'), name='checkout_page'),
    path('about.html', views.about_page, name='about_page'),
    path('projects.html', views.projects_page, name='projects_page'),
    path('donate.html', views.donate_page, name='donate_page'),
    path('contact.html', views.contact_page, name='contact_page'),
    path('test-navbar.html', TemplateView.as_view(template_name='test_navbar.html'), name='test_navbar'),
    
    # Cart API endpoints
    path('api/cart/add/', views.add_to_cart, name='add_to_cart'),
    path('api/cart/update/', views.update_cart_item, name='update_cart_item'),
    path('api/cart/remove/', views.remove_cart_item, name='remove_cart_item'),
    path('api/cart/clear/', views.clear_cart, name='clear_cart'),
    path('api/cart/count/', views.get_cart_count, name='get_cart_count'),
    path('api/cart/items/', views.get_cart_items, name='get_cart_items'),
    
    # Wishlist endpoints
    path('api/wishlist/add/', views.add_to_wishlist, name='add_to_wishlist'),
    path('api/wishlist/remove/', views.remove_from_wishlist, name='remove_from_wishlist'),
    path('wishlist.html', views.view_wishlist, name='wishlist_page'),
    
    # Save for Later endpoints
    path('api/save-for-later/save/', views.save_for_later, name='save_for_later'),
    path('api/save-for-later/move-to-cart/', views.move_to_cart, name='move_to_cart'),
    path('save-for-later.html', views.view_save_for_later, name='save_for_later_page'),
    
    # Checkout endpoints
    path('checkout.html', views.checkout_page, name='checkout_page'),
    path('api/checkout/process/', views.process_checkout, name='process_checkout'),
    path('order-confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    
    # Monnify payment endpoints
    path('api/monnify/initialize-payment/', views.initialize_monnify_payment, name='initialize_monnify_payment'),
    path('payment/monnify/callback/', views.monnify_payment_callback, name='monnify_payment_callback'),
    # path('api/monnify/verify-payment/<str:paymentReference>/', views.verify_monnify_payment, name='verify_monnify_payment'),
    
    # Debug endpoints
    path('api/debug/payment-methods/', views.debug_payment_methods, name='debug_payment_methods'),
    
    # Analytics API endpoints
    path('api/analytics/live-data/', views.analytics_live_data, name='analytics_live_data'),
    path('api/analytics/track-product/', views.track_product_interaction, name='track_product_interaction'),
    path('api/analytics/track-page/', views.track_page_view, name='track_page_view'),
    
    path('custom-admin/', include('ecommerce_admin.urls')),
    path('staff/', include('ecommerce_admin.staff_urls')),
    path('customer/', include('ecommerce_admin.customer_urls')),
    path('accounts/login/', views.admin_login, name='admin_login'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
