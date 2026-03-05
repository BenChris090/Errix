from django.urls import path
from . import views

app_name = 'customer'

urlpatterns = [
    path('register/', views.customer_register, name='register'),
    path('login/', views.customer_login, name='login'),
    path('logout/', views.customer_logout, name='logout'),
    path('dashboard/', views.customer_dashboard, name='dashboard'),
    path('profile/', views.customer_profile, name='profile'),
    path('orders/', views.customer_orders, name='orders'),
    path('orders/<str:order_id>/', views.customer_order_detail, name='order_detail'),
    path('wishlist/', views.customer_wishlist, name='wishlist'),
    path('support/', views.customer_support, name='support'),
    path('support/ticket/<int:ticket_id>/', views.customer_ticket_detail, name='ticket_detail'),
    path('support/create/', views.customer_create_ticket, name='create_ticket'),
    path('support/ticket/<int:ticket_id>/reply/', views.customer_ticket_reply, name='ticket_reply'),
    path('support/ticket/<int:ticket_id>/reopen/', views.customer_ticket_reopen, name='ticket_reopen'),
    path('support/ticket/<int:ticket_id>/close/', views.customer_ticket_close, name='ticket_close'),
]

