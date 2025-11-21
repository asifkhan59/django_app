import os
import django
from django.core.management import execute_from_command_line

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stripe_store.settings')
django.setup()

# Check if database works
from store.models import Product

print("🔍 Checking database...")
products = Product.objects.all()
print(f"✅ Found {products.count()} products in database")

print("🚀 Starting server...")
execute_from_command_line(['setup.py', 'runserver', '8000'])