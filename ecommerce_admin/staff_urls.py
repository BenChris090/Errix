from django.urls import path
from . import views

app_name = 'staff'

urlpatterns = [
    path('login/', views.staff_login, name='login'),
    path('logout/', views.staff_logout, name='logout'),
    path('dashboard/', views.staff_dashboard, name='dashboard'),
    path('products/', views.staff_products, name='products'),
    path('support-tickets/', views.staff_support_tickets, name='support_tickets'),
    path('support-tickets/<int:ticket_id>/', views.staff_ticket_detail, name='ticket_detail'),
    path('support-tickets/<int:ticket_id>/reply/', views.staff_ticket_reply, name='ticket_reply'),
    path('support-tickets/<int:ticket_id>/update-status/', views.staff_ticket_update_status, name='ticket_update_status'),
]

