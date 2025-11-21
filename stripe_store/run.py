#!/usr/bin/env python
import os

import subprocess
import secrets



def generate_secret_key():
    return secrets.token_urlsafe(50)

def run_command(command):
    """Run a shell command and return success status"""
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr

def fix_settings_file():
    """Fix the settings.py file if it has errors"""
    settings_path = 'stripe_store/settings.py'
    
    if os.path.exists(settings_path):
        with open(settings_path, 'r') as f:
            content = f.read()
        
        # Fix BACKED to BACKEND
        content = content.replace("'BACKED'", "'BACKEND'")
        
        with open(settings_path, 'w') as f:
            f.write(content)
        print("✅ Fixed settings.py file")

def main():
    print("🚀 Setting up Django Stripe Store...")
    
    # Fix settings file first
    print("🔧 Checking settings file...")
    fix_settings_file()
    
    # Check if .env exists, if not create it
    if not os.path.exists('.env'):
        print("📝 Creating .env file...")
        env_content = f"""# Django
SECRET_KEY={generate_secret_key()}
DEBUG=True

# Stripe
STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key_here
STRIPE_SECRET_KEY=sk_test_your_secret_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here
"""
        with open('.env', 'w') as env_file:
            env_file.write(env_content)
        print("✅ .env file created")
    
    # Install requirements
    print("📦 Installing Python dependencies...")
    success, output = run_command('pip install -r requirements.txt')
    if not success:
        print(f"❌ Failed to install dependencies: {output}")
        print("💡 Trying individual package installation...")
        
        packages = ['Django==4.2.7', 'stripe==7.14.0', 'python-dotenv==1.0.0']
        for package in packages:
            print(f"Installing {package}...")
            success, output = run_command(f'pip install {package}')
            if not success:
                print(f"⚠️ Failed to install {package}: {output}")
    
    print("✅ Dependencies installation attempted")
    
    # Run migrations
    print("🗄️ Running database migrations...")
    success, output = run_command('python manage.py makemigrations')
    if not success:
        print(f"❌ Failed to create migrations: {output}")
        print("💡 Trying alternative approach...")
        return
    
    success, output = run_command('python manage.py migrate')
    if not success:
        print(f"❌ Failed to run migrations: {output}")
        return
    
    print("✅ Database migrations completed")
    
    # Create sample products
    print("🛍️ Creating sample products...")
    try:
        # Create products directly in Python
        import django
        django.setup()
        
        from store.models import Product
        
        products_data = [
            {'name': 'Laptop', 'description': 'High-performance laptop', 'price': 999.99, 'stripe_price_id': 'price_1Sample1'},
            {'name': 'Smartphone', 'description': 'Latest smartphone', 'price': 699.99, 'stripe_price_id': 'price_1Sample2'},
            {'name': 'Headphones', 'description': 'Wireless noise-cancelling headphones', 'price': 199.99, 'stripe_price_id': 'price_1Sample3'},
        ]
        
        for product_data in products_data:
            if not Product.objects.filter(name=product_data['name']).exists():
                Product.objects.create(**product_data)
                print(f"✅ Created product: {product_data['name']}")
            else:
                print(f"ℹ️ Product already exists: {product_data['name']}")
                
    except Exception as e:
        print(f"⚠️ Could not create sample products: {e}")
        print("💡 You can create products manually in the admin panel")
    
    # Create superuser prompt
    create_superuser = input("🤔 Create a superuser? (y/n): ").lower().strip()
    if create_superuser in ['y', 'yes']:
        success, output = run_command('python manage.py createsuperuser')
        if success:
            print("✅ Superuser created")
        else:
            print("⚠️ Superuser creation failed or was cancelled")
    else:
        print("ℹ️ You can create a superuser later with: python manage.py createsuperuser")
    
    print("\n🎉 Setup completed!")
    print("\n📋 Next steps:")
    print("1. Run: python manage.py runserver")
    print("2. Visit: http://localhost:8000")
    print("3. Update .env with your Stripe keys from https://dashboard.stripe.com/test/apikeys")
    print("4. For admin: http://localhost:8000/admin")

if __name__ == '__main__':
    main()