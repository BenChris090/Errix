#!/usr/bin/env python
"""
Migration script to import data from Node.js setup to Django
This script helps you migrate your existing e-commerce data
"""

import os
import sys
import django
import json
from decimal import Decimal
from datetime import datetime

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'errix_admin.settings')
django.setup()

from ecommerce_admin.models import Category, Product, Customer, Order, OrderItem, Campaign

def migrate_from_json_files():
    """
    Migrate data from JSON files if they exist
    """
    print("🔄 Starting migration from Node.js setup...")
    
    # Check for existing data files
    data_files = {
        'products': '../data/products.json',
        'customers': '../data/customers.json',
        'orders': '../data/orders.json'
    }
    
    migrated_count = 0
    
    for data_type, file_path in data_files.items():
        if os.path.exists(file_path):
            print(f"📁 Found {data_type} data file: {file_path}")
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if data_type == 'products':
                    migrated_count += migrate_products(data)
                elif data_type == 'customers':
                    migrated_count += migrate_customers(data)
                elif data_type == 'orders':
                    migrated_count += migrate_orders(data)
                    
            except Exception as e:
                print(f"❌ Error migrating {data_type}: {e}")
        else:
            print(f"⚠️  No {data_type} data file found at {file_path}")
    
    print(f"\n✅ Migration completed! {migrated_count} records migrated.")
    return migrated_count

def migrate_products(products_data):
    """Migrate products data"""
    count = 0
    print("👜 Migrating products...")
    
    # Create default category if none exists
    default_category, created = Category.objects.get_or_create(
        name='General',
        defaults={'description': 'General products category'}
    )
    
    for product_data in products_data:
        try:
            # Extract product data
            product_id = product_data.get('id', f"PROD-{count+1:03d}")
            name = product_data.get('name', 'Unnamed Product')
            description = product_data.get('description', '')
            price = Decimal(str(product_data.get('price', 0)))
            status = product_data.get('status', 'active')
            image_url = product_data.get('image_url', '')
            stock_quantity = product_data.get('stock_quantity', 0)
            
            # Create or update product
            product, created = Product.objects.update_or_create(
                id=product_id,
                defaults={
                    'name': name,
                    'description': description,
                    'price': price,
                    'category': default_category,
                    'status': status,
                    'image_url': image_url,
                    'stock_quantity': stock_quantity
                }
            )
            
            if created:
                print(f"   ✅ Created: {name}")
            else:
                print(f"   🔄 Updated: {name}")
            
            count += 1
            
        except Exception as e:
            print(f"   ❌ Error with product {product_data.get('name', 'Unknown')}: {e}")
    
    return count

def migrate_customers(customers_data):
    """Migrate customers data"""
    count = 0
    print("👥 Migrating customers...")
    
    for customer_data in customers_data:
        try:
            # Extract customer data
            email = customer_data.get('email', f"customer{count+1}@example.com")
            first_name = customer_data.get('first_name', 'Unknown')
            last_name = customer_data.get('last_name', 'Customer')
            phone = customer_data.get('phone', '')
            address = customer_data.get('address', '')
            city = customer_data.get('city', '')
            state = customer_data.get('state', '')
            country = customer_data.get('country', 'Nigeria')
            
            # Create or update customer
            customer, created = Customer.objects.update_or_create(
                email=email,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'phone': phone,
                    'address': address,
                    'city': city,
                    'state': state,
                    'country': country,
                    'is_active': True
                }
            )
            
            if created:
                print(f"   ✅ Created: {first_name} {last_name}")
            else:
                print(f"   🔄 Updated: {first_name} {last_name}")
            
            count += 1
            
        except Exception as e:
            print(f"   ❌ Error with customer {customer_data.get('email', 'Unknown')}: {e}")
    
    return count

def migrate_orders(orders_data):
    """Migrate orders data"""
    count = 0
    print("📦 Migrating orders...")
    
    for order_data in orders_data:
        try:
            # Extract order data
            order_id = order_data.get('order_id', f"ORDER-{count+1:03d}")
            customer_email = order_data.get('customer_email', '')
            total_amount = Decimal(str(order_data.get('total_amount', 0)))
            status = order_data.get('status', 'pending')
            payment_status = order_data.get('payment_status', 'pending')
            payment_method = order_data.get('payment_method', '')
            shipping_address = order_data.get('shipping_address', '')
            notes = order_data.get('notes', '')
            
            # Find customer
            try:
                customer = Customer.objects.get(email=customer_email)
            except Customer.DoesNotExist:
                print(f"   ⚠️  Customer not found: {customer_email}, skipping order")
                continue
            
            # Create or update order
            order, created = Order.objects.update_or_create(
                order_id=order_id,
                defaults={
                    'customer': customer,
                    'total_amount': total_amount,
                    'status': status,
                    'payment_status': payment_status,
                    'payment_method': payment_method,
                    'shipping_address': shipping_address,
                    'notes': notes
                }
            )
            
            if created:
                print(f"   ✅ Created: Order {order_id}")
            else:
                print(f"   🔄 Updated: Order {order_id}")
            
            count += 1
            
        except Exception as e:
            print(f"   ❌ Error with order {order_data.get('order_id', 'Unknown')}: {e}")
    
    return count

def create_sample_campaigns():
    """Create sample marketing campaigns"""
    print("📢 Creating sample campaigns...")
    
    now = datetime.now()
    
    # Your Meta ad campaign data
    meta_campaign = Campaign.objects.create(
        name='Meta Ads Campaign',
        description='Facebook/Meta advertising campaign for leather products',
        status='active',
        start_date=now.replace(day=now.day-2),  # Started 2 days ago
        end_date=now.replace(day=now.day+28),   # 30 days total
        budget=Decimal('50000.00'),
        spent_amount=Decimal('2912.54'),
        target_audience='Facebook users in Nigeria, aged 25-45, interested in fashion'
    )
    
    print(f"   ✅ Created Meta campaign: ₦{meta_campaign.spent_amount} spent")

def main():
    """Main migration function"""
    print("🚀 Errix Originals - Node.js to Django Migration")
    print("=" * 50)
    
    # Check if Django is ready
    try:
        from django.conf import settings
        print(f"✅ Django project: {settings.BASE_DIR}")
    except Exception as e:
        print(f"❌ Django not ready: {e}")
        return
    
    # Start migration
    migrated_count = migrate_from_json_files()
    
    # Create sample campaigns
    create_sample_campaigns()
    
    # Summary
    print("\n📊 Migration Summary:")
    print(f"   • Products: {Product.objects.count()}")
    print(f"   • Customers: {Customer.objects.count()}")
    print(f"   • Orders: {Order.objects.count()}")
    print(f"   • Categories: {Category.objects.count()}")
    print(f"   • Campaigns: {Campaign.objects.count()}")
    
    print(f"\n🔗 Visit your admin at: http://localhost:8000/admin/")
    print("   Login with: admin / admin123")
    
    if migrated_count > 0:
        print(f"\n🎉 Successfully migrated {migrated_count} records!")
    else:
        print("\n💡 No existing data found to migrate.")
        print("   Your Django admin is ready with sample data!")

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        sys.exit(1)
