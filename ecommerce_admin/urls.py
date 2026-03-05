from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'custom_admin'

urlpatterns = [
    # Existing URLs
    path('', views.admin_dashboard, name='dashboard'),
    path('products/', views.admin_products, name='products'),
    path('products/<str:product_id>/edit/', views.edit_product, name='edit_product'),
    path('products/<str:product_id>/update/', views.update_product, name='update_product'),
    path('products/<str:product_id>/view/', views.view_product, name='view_product'),
    path('orders/', views.admin_orders, name='orders'),
    path('orders/<int:order_id>/edit/', views.edit_order, name='edit_order'),
    path('orders/<int:order_id>/update/', views.update_order, name='update_order'),
    path('orders/<int:order_id>/view/', views.view_order, name='view_order'),
    path('customers/', views.admin_customers, name='customers'),
    path('analytics/', views.admin_analytics, name='analytics'),
    path('campaigns/', views.admin_campaigns, name='campaigns'),
    path('discounts/', views.admin_discounts, name='discounts'),
    path('customer-habits/', views.admin_customer_habits, name='customer_habits'),
    path('recent-impact/', views.admin_recent_impact, name='recent_impact'),
    path('recent-impact/add/', views.add_impact, name='add_impact'),
    path('recent-impact/<int:impact_id>/edit/', views.edit_impact, name='edit_impact'),
    path('recent-impact/<int:impact_id>/view/', views.view_impact, name='view_impact'),
    path('recent-impact/<int:impact_id>/delete/', views.delete_impact, name='delete_impact'),
    path('security/', views.admin_security, name='security'),
    path('email/', views.admin_email, name='email'),
    path('logout/', views.admin_logout, name='logout'),
    
    # New Comprehensive Admin URLs
    path('flash-sale/', views.admin_flash_sale, name='flash_sale'),
    path('transactions/', views.admin_transactions, name='transactions'),
    path('expenses/', views.admin_expenses, name='expenses'),
    path('integrations/', views.admin_integrations, name='integrations'),
    path('payment-methods/', views.admin_payment_methods, name='payment_methods'),
    path('payment-methods/create/', views.create_payment_method, name='create_payment_method'),
    path('payment-methods/<int:method_id>/', views.get_payment_method, name='get_payment_method'),
    path('payment-methods/<int:method_id>/update/', views.update_payment_method, name='update_payment_method'),
    path('payment-methods/<int:method_id>/delete/', views.delete_payment_method, name='delete_payment_method'),
    path('payment-methods/<int:method_id>/test/', views.test_payment_method, name='test_payment_method'),
    path('payment-methods/test-all/', views.test_all_payment_methods, name='test_all_payment_methods'),
    path('payment-methods/<int:method_id>/toggle-status/', views.toggle_payment_method_status, name='toggle_payment_method_status'),
    path('store-info/', views.admin_store_info, name='store_info'),
    path('shipping/', views.admin_shipping, name='shipping'),
    path('taxes/', views.admin_taxes, name='taxes'),
    path('referrals/', views.admin_referrals, name='referrals'),
    path('staff-account/', views.admin_staff_account, name='staff_account'),
    path('location/', views.admin_location, name='location'),
    path('general-settings/', views.admin_general_settings, name='general_settings'),
    path('site-customisation/', views.admin_site_customisation, name='site_customisation'),
    path('display-message/', views.admin_display_message, name='display_message'),
    path('subscription/', views.admin_subscription, name='subscription'),
    path('bank-details/', views.admin_bank_details, name='bank_details'),
    path('domains/', views.admin_domains, name='domains'),
    path('api-keys/', views.admin_api_key, name='api_keys'),
]
