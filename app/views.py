from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from app.models import *
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
import json

from .forms import RegisterUserForm
from .models import Product

from app.models import Orders, Profile

def index_page(request):
    orders = Orders.objects.all().order_by('-created_at')
    profiles = Profile.objects.all()

    profile_id = request.GET.get('profile_id')
    if profile_id:
        orders = orders.filter(profile_id=profile_id)

    context = {
        'orders': orders,
        'profiles': profiles,
    }
    return render(request, "pages/index.html", context)


def staff_page(request):
    orders = Orders.objects.all()
    ingredients = Ingredient.objects.all()
    context = {
        'active_orders': orders,
        'ingredients': ingredients
    }
    return render(request, 'pages/staff.html', context)

def menu_page(request):
    products = Product.objects.filter(is_active=True)
    return render(request, 'pages/menu.html', {'products': products})

def register_page(request):
    if request.user.is_authenticated:
        return redirect("/")

    if request.method == "POST":
        form = RegisterUserForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("/")
    else:
        form = RegisterUserForm()

    return render(request, "registration/register.html", {"form": form})

@login_required
def profile_page(request, username):
    user = get_object_or_404(User, username=username)
    profile, created = Profile.objects.get_or_create(user=user)
    if request.method == "POST":
        description = request.POST.get("description")
        profile.description = description
        profile.save()
        return redirect("/", username=username)

    last_orders = Orders.objects.filter(profile=user.id).order_by('-created_at')[:5]
    context = {
        "user": user,
        "profile": profile,
        "last_orders": last_orders,
    }
    return render(request, "pages/profile.html", context)

def balance_page(request):
    return render(request, "pages/balance.html")


def order_handler(request):
    id = request.GET.get('username', '')
    products = request.GET.get('products', '')

    missing_ingredients = {}
    product_quantities = {}

    for item in products.split('W'):
        if item and 'x' in item:
            product_id = int(item.split('x')[0])
            quantity = int(item.split('x')[1])
            product_quantities[product_id] = product_quantities.get(product_id, 0) + quantity

    for product_id, quantity in product_quantities.items():
        product = Product.objects.get(id=product_id)
        recipe_items = RecipeItem.objects.filter(product=product)

        for recipe in recipe_items:
            ingredient = recipe.ingredient
            needed_amount = recipe.amount * quantity

            if ingredient.quantity < needed_amount:
                missing_ingredients[ingredient.name] = {
                    'available': float(ingredient.quantity),
                    'needed': float(needed_amount)
                }


    if missing_ingredients:
        order = Orders.objects.create(
            profile=id,
            status='new'
        )
        return JsonResponse({
            'status': 'error',
            'error': 'missing_ingredients',
            'missing_ingredients': missing_ingredients
        }, status=400)

    profile = Profile.objects.get(id=id)
    total = 0

    for product_id, quantity in product_quantities.items():
        product = Product.objects.get(id=product_id)
        total += product.price * quantity

    if profile.balance < total:
        return JsonResponse({
            'status': 'error',
            'error': 'insufficient_funds',
            'balance': float(profile.balance),
            'needed': float(total)
        }, status=400)

    order = Orders.objects.create(
        profile=id,
        status='new'
    )

    for product_id, quantity in product_quantities.items():
        product = Product.objects.get(id=product_id)

        for _ in range(quantity):
            OrderItem.objects.create(
                product_name=product.name,
                price=product.price,
                order=order
            )

        recipe_items = RecipeItem.objects.filter(product=product)
        for recipe in recipe_items:
            ingredient = recipe.ingredient
            ingredient.quantity -= recipe.amount * quantity
            ingredient.save()

    profile.balance -= total
    profile.save()

    return JsonResponse({
        'status': 'success',
        'total': float(total),
        'new_balance': float(profile.balance)
    }, status=200)



@staff_member_required
@require_POST
@csrf_exempt
def update_order_status(request, order_id):
    try:
        data = json.loads(request.body)
        new_status = data.get('status')

        order = Orders.objects.get(id=order_id)
        order.status = new_status
        order.save()

        return JsonResponse({'success': True, 'status': new_status})
    except Orders.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Заказ не найден'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


def poll_active_orders(request):
    active_orders = Orders.objects.filter(status__in=['new', 'inProgress', 'ready']).order_by('-created_at')

    orders_data = []
    for order in active_orders:
        items = []
        for item in order.items.all():
            items.append({
                'name': item.product_name,
                'price': float(item.price),
                'quantity': getattr(item, 'quantity', 1)
            })
        orders_data.append({
            'id': order.id,
            'profile': str(order.profile),
            'created_at': order.created_at.strftime("%d.%m.%Y %H:%M"),
            'status': order.status,
            'items': items,
            'total': float(order.calculate_total()) if hasattr(order, 'calculate_total') else 0
        })

    return JsonResponse({
        'active_orders': orders_data,
        'count': len(orders_data)
    })


def poll_completed_orders(request):
    completed_orders = Orders.objects.filter(status__in=['completed', 'cancelled']).order_by('-created_at')

    orders_data = []
    for order in completed_orders:
        items = []
        for item in order.items.all():
            items.append({
                'name': item.product_name,
                'price': float(item.price),
                'quantity': getattr(item, 'quantity', 1)
            })
        orders_data.append({
            'id': order.id,
            'profile': str(order.profile),
            'created_at': order.created_at.strftime("%d.%m.%Y %H:%M"),
            'status': order.status,
            'items': items,
            'total': float(order.calculate_total()) if hasattr(order, 'calculate_total') else 0
        })

    return JsonResponse({
        'completed_orders': orders_data,
        'count': len(orders_data)
    })


def poll_user_orders(request):
    user_id = request.GET.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'No user_id'}, status=400)

    user_orders = Orders.objects.filter(profile_id=user_id).order_by('-created_at')

    orders_data = []
    for order in user_orders:
        items = []
        for item in order.items.all():
            items.append({
                'name': item.product_name,
                'price': float(item.price),
                'quantity': getattr(item, 'quantity', 1)
            })
        orders_data.append({
            'id': order.id,
            'profile': str(order.profile),
            'created_at': order.created_at.strftime("%d.%m.%Y %H:%M"),
            'status': order.status,
            'status_text': {
                'new': 'Новый',
                'inProgress': 'В процессе',
                'ready': 'Готов',
                'completed': 'Завершен',
                'cancelled': 'Отменен'
            }.get(order.status, order.status),
            'items': items,
            'total': float(order.calculate_total()) if hasattr(order, 'calculate_total') else 0
        })

    return JsonResponse({
        'orders': orders_data,
        'count': len(orders_data)
    })