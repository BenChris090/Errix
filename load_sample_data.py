#!/usr/bin/env python
"""
Sample data loader for Errix Originals Django Admin
Run this script to populate your database with sample data
"""

import os
import sys
import django
from decimal import Decimal
from datetime import datetime, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'errix_admin.settings')
django.setup()

from ecommerce_admin.models import Category, Product, Customer, Order, OrderItem, Campaign
from django.contrib.auth.models import User

def create_sample_data():
    print("🚀 Creating sample data for Errix Originals...")
    
    # Create Categories
    print("📁 Creating categories...")
    categories = {
        'footwear': Category.objects.create(
            name='Footwear',
            description='Premium leather shoes, sandals, and boots'
        ),
        'accessories': Category.objects.create(
            name='Accessories',
            description='Belts, wallets, and leather accessories'
        ),
        'bags': Category.objects.create(
            name='Bags & Wallets',
            description='Handcrafted leather bags and wallets'
        )
    }
    
    # Create Products
    print("👜 Creating products...")
    products = {
        'sandals': Product.objects.create(
            id='SANDAL-001',
            name='Classic Leather Sandals',
            description='Handcrafted leather sandals with premium comfort and durability. Perfect for casual and formal occasions.',
            price=Decimal('15000.00'),
            category=categories['footwear'],
            status='active',
            image_url='https://images.unsplash.com/photo-1543163521-1bf539c55dd2?w=400',
            stock_quantity=25
        ),
        'shoes': Product.objects.create(
            id='SHOE-001',
            name='Premium Leather Oxford Shoes',
            description='Elegant oxford shoes made from the finest Italian leather. Perfect for business and formal events.',
            price=Decimal('25000.00'),
            category=categories['footwear'],
            status='active',
            image_url='https://images.unsplash.com/photo-1549298916-b41d501d3772?w=400',
            stock_quantity=15
        ),
        'belt': Product.objects.create(
            id='BELT-001',
            name='Genuine Leather Belt',
            description='Classic leather belt with brass buckle. Available in black and brown.',
            price=Decimal('8000.00'),
            category=categories['accessories'],
            status='active',
            image_url='https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400',
            stock_quantity=30
        ),
        'wallet': Product.objects.create(
            id='WALLET-001',
            name='Leather Bifold Wallet',
            description='Handcrafted bifold wallet with multiple card slots and coin pocket.',
            price=Decimal('12000.00'),
            category=categories['bags'],
            status='active',
            image_url='https://images.unsplash.com/photo-1627123424574-724758594e93?w=400',
            stock_quantity=20
        )
    }
    
    # Create Customers
    print("👥 Creating customers...")
    customers = {
        'john': Customer.objects.create(
            first_name='John',
            last_name='Doe',
            email='john.doe@example.com',
            phone='+2348012345678',
            address='123 Victoria Island, Lagos',
            city='Lagos',
            state='Lagos',
            postal_code='100001',
            country='Nigeria'
        ),
        'sarah': Customer.objects.create(
            first_name='Sarah',
            last_name='Johnson',
            email='sarah.j@example.com',
            phone='+2348098765432',
            address='456 Ikeja GRA, Lagos',
            city='Lagos',
            state='Lagos',
            postal_code='100002',
            country='Nigeria'
        ),
        'mike': Customer.objects.create(
            first_name='Mike',
            last_name='Williams',
            email='mike.w@example.com',
            phone='+2348055555555',
            address='789 Wuse Zone 2, Abuja',
            city='Abuja',
            state='FCT',
            postal_code='900001',
            country='Nigeria'
        )
    }
    
    # Create Orders
    print("📦 Creating orders...")
    orders = {
        'order1': Order.objects.create(
            customer=customers['john'],
            total_amount=Decimal('23000.00'),
            status='delivered',
            payment_status='paid',
            payment_method='card',
            shipping_address='123 Victoria Island, Lagos, Nigeria',
            notes='Please deliver in the afternoon'
        ),
        'order2': Order.objects.create(
            customer=customers['sarah'],
            total_amount=Decimal('15000.00'),
            status='processing',
            payment_status='paid',
            payment_method='transfer',
            shipping_address='456 Ikeja GRA, Lagos, Nigeria'
        ),
        'order3': Order.objects.create(
            customer=customers['mike'],
            total_amount=Decimal('37000.00'),
            status='shipped',
            payment_status='paid',
            payment_method='card',
            shipping_address='789 Wuse Zone 2, Abuja, Nigeria'
        )
    }
    
    # Create Order Items
    print("📋 Creating order items...")
    OrderItem.objects.create(
        order=orders['order1'],
        product=products['sandals'],
        quantity=1,
        price=Decimal('15000.00')
    )
    OrderItem.objects.create(
        order=orders['order1'],
        product=products['belt'],
        quantity=1,
        price=Decimal('8000.00')
    )
    
    OrderItem.objects.create(
        order=orders['order2'],
        product=products['sandals'],
        quantity=1,
        price=Decimal('15000.00')
    )
    
    OrderItem.objects.create(
        order=orders['order3'],
        product=products['shoes'],
        quantity=1,
        price=Decimal('25000.00')
    )
    OrderItem.objects.create(
        order=orders['order3'],
        product=products['wallet'],
        quantity=1,
        price=Decimal('12000.00')
    )
    
    # Create Campaigns
    print("📢 Creating campaigns...")
    now = datetime.now()
    Campaign.objects.create(
        name='Summer Collection Launch',
        description='Launch campaign for our new summer leather collection',
        status='active',
        start_date=now - timedelta(days=30),
        end_date=now + timedelta(days=30),
        budget=Decimal('100000.00'),
        spent_amount=Decimal('2912.54'),
        target_audience='Fashion-conscious adults aged 25-45 in Lagos and Abuja'
    )
    
    Campaign.objects.create(
        name='Holiday Season Promotion',
        description='Special discounts for the holiday season',
        status='draft',
        start_date=now + timedelta(days=60),
        end_date=now + timedelta(days=120),
        budget=Decimal('150000.00'),
        spent_amount=Decimal('0.00'),
        target_audience='All customers with focus on gift buyers'
    )
    
    print("✅ Sample data created successfully!")
    print("\n📊 Summary:")
    print(f"   • Categories: {Category.objects.count()}")
    print(f"   • Products: {Product.objects.count()}")
    print(f"   • Customers: {Customer.objects.count()}")
    print(f"   • Orders: {Order.objects.count()}")
    print(f"   • Campaigns: {Campaign.objects.count()}")
    print(f"\n🔗 Visit your admin at: http://localhost:8000/admin/")
    print("   Login with: admin / admin123")

if __name__ == '__main__':
    try:
        create_sample_data()
    except Exception as e:
        print(f"❌ Error creating sample data: {e}")
        sys.exit(1)
