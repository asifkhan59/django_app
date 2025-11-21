import stripe
import json
from django.conf import settings
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Product, Order, OrderItem

stripe.api_key = settings.STRIPE_SECRET_KEY

def index(request):
    products = Product.objects.all()[:3]
    
    user_orders = []
    if request.user.is_authenticated:
        user_orders = Order.objects.filter(user=request.user, status='paid').order_by('-created_at')
    
    context = {
        'products': products,
        'orders': user_orders,
        'stripe_publishable_key': settings.STRIPE_PUBLISHABLE_KEY,
    }
    return render(request, 'store/index.html', context)

@require_POST
@login_required
def create_payment_intent(request):
    try:
        data = json.loads(request.body)
        quantities = data.get('quantities', {})
        
        total_amount = 0
        line_items = []
        order_items_data = []
        
        for product_id, quantity in quantities.items():
            if quantity and int(quantity) > 0:
                try:
                    product = Product.objects.get(id=product_id)
                    quantity_int = int(quantity)
                    line_total = product.price * quantity_int
                    total_amount += line_total
                    
                    line_items.append({
                        'price': product.stripe_price_id,
                        'quantity': quantity_int,
                    })
                    
                    order_items_data.append({
                        'product': product,
                        'quantity': quantity_int,
                        'price': product.price
                    })
                except (Product.DoesNotExist, ValueError):
                    continue
        
        if total_amount <= 0:
            return JsonResponse({'error': 'No items selected'}, status=400)
        
        intent = stripe.PaymentIntent.create(
            amount=int(total_amount * 100),
            currency='usd',
            metadata={
                'user_id': request.user.id,
            }
        )
        
        order = Order.objects.create(
            user=request.user,
            stripe_payment_intent_id=intent.id,
            total_amount=total_amount,
            status='pending'
        )
        
        for item_data in order_items_data:
            OrderItem.objects.create(
                order=order,
                product=item_data['product'],
                quantity=item_data['quantity'],
                price=item_data['price']
            )
        
        return JsonResponse({
            'clientSecret': intent.client_secret,
            'order_id': order.id
        })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@csrf_exempt
@require_POST
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        return HttpResponse(status=400)
    
    if event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        try:
            order = Order.objects.get(
                stripe_payment_intent_id=payment_intent['id']
            )
            order.status = 'paid'
            order.save()
            print(f"Order {order.id} marked as paid via webhook")
        except Order.DoesNotExist:
            print(f"Order not found for payment intent {payment_intent['id']}")
    
    elif event['type'] == 'payment_intent.payment_failed':
        payment_intent = event['data']['object']
        try:
            order = Order.objects.get(
                stripe_payment_intent_id=payment_intent['id']
            )
            order.status = 'failed'
            order.save()
            print(f"Order {order.id} marked as failed via webhook")
        except Order.DoesNotExist:
            print(f"Order not found for payment intent {payment_intent['id']}")
    
    return HttpResponse(status=200)

@login_required
def payment_success(request):
    order_id = request.GET.get('order_id')
    if order_id:
        try:
            order = Order.objects.get(id=order_id, user=request.user)
            if order.status == 'pending':
                order.status = 'paid'
                order.save()
            messages.success(request, 'Payment completed successfully!')
        except Order.DoesNotExist:
            messages.error(request, 'Order not found.')
    
    return redirect('index')

@login_required
def payment_cancel(request):
    messages.info(request, 'Payment was cancelled.')
    return redirect('index')