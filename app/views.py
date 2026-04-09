from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from app.models import *
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_http_methods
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

    order = Orders.objects.create(
        profile=id,
        status='new'
    )

    ingredients_needed = {}

    for item in products.split('W'):
        if item and 'x' in item:
            product_id = item.split('x')[0]
            quantity = int(item.split('x')[1])
            product = Product.objects.get(id=product_id)

            recipe_items = RecipeItem.objects.filter(product=product)

            for recipe_item in recipe_items:
                ingredient = recipe_item.ingredient
                required_amount = recipe_item.amount * quantity

                if ingredient.id in ingredients_needed:
                    ingredients_needed[ingredient.id]['amount'] += required_amount
                else:
                    ingredients_needed[ingredient.id] = {
                        'ingredient': ingredient,
                        'amount': required_amount
                    }

    for ingredient_data in ingredients_needed.values():
        ingredient = ingredient_data['ingredient']
        required_amount = ingredient_data['amount']

        if ingredient.quantity < required_amount:
            order.delete()
            return JsonResponse({
                'status': 'error',
                'message': f'Недостаточно ингредиента "{ingredient.name}". Закажите другой продукт. Приносим извинения за предоставленные неудобства.'
            }, status=400)

    for item in products.split('W'):
        if item and 'x' in item:
            product_id = item.split('x')[0]
            quantity = int(item.split('x')[1])
            product = Product.objects.get(id=product_id)

            for _ in range(quantity):
                OrderItem.objects.create(
                    product_name=product.name,
                    price=product.price,
                    order=order
                )

            recipe_items = RecipeItem.objects.filter(product=product)
            for recipe_item in recipe_items:
                ingredient = recipe_item.ingredient
                required_amount = recipe_item.amount * quantity

                ingredient.quantity -= required_amount
                ingredient.save()

    total_amount = order.calculate_total()
    user = Profile.objects.get(user_id=id)

    if user.balance < total_amount:
        for item in products.split('W'):
            if item and 'x' in item:
                product_id = item.split('x')[0]
                quantity = int(item.split('x')[1])
                product = Product.objects.get(id=product_id)

                recipe_items = RecipeItem.objects.filter(product=product)
                for recipe_item in recipe_items:
                    ingredient = recipe_item.ingredient
                    required_amount = recipe_item.amount * quantity

                    ingredient.quantity += required_amount
                    ingredient.save()

        order.delete()
        return JsonResponse({
            'status': 'error',
            'message': f'Недостаточно средств на балансе. Баланс: ${user.balance:.2f}, сумма заказа: ${total_amount:.2f}'
        }, status=400)

    user.balance -= total_amount
    user.save()

    return JsonResponse({
        'status': 'success',
        'message': f'Заказ успешно оформлен! Сумма: ${total_amount:.2f}',
        'order_id': order.id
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
@staff_member_required
def staff_ingredients_page(request):
    orders = Orders.objects.all()
    ingredients = Ingredient.objects.all()
    context = {
        'active_orders': orders,
        'ingredients': ingredients
    }
    return render(request, 'pages/ingredients.html', context)

def get_ingredients(request):
    ingredients = Ingredient.objects.all()
    data = {
        'ingredients': [
            {
                'id': i.id,
                'name': i.name,
                'quantity': float(i.quantity),
                'unit': i.unit
            } for i in ingredients
        ]
    }
    return JsonResponse(data)

@csrf_exempt
@require_http_methods(["POST"])
def create_ingredient(request):
    try:
        data = json.loads(request.body)
        ingredient = Ingredient.objects.create(
            name=data['name'],
            quantity=data['quantity'],
            unit=data['unit']
        )
        return JsonResponse({'success': True, 'id': ingredient.id})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@csrf_exempt
@require_http_methods(["POST"])
def update_ingredient(request, ingredient_id):
    try:
        data = json.loads(request.body)
        ingredient = Ingredient.objects.get(id=ingredient_id)
        ingredient.name = data['name']
        ingredient.quantity = data['quantity']
        ingredient.unit = data['unit']
        ingredient.save()
        return JsonResponse({'success': True})
    except Ingredient.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Ингредиент не найден'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@csrf_exempt
@require_http_methods(["POST"])
def delete_ingredient(request, ingredient_id):
    try:
        ingredient = Ingredient.objects.get(id=ingredient_id)
        ingredient.delete()
        return JsonResponse({'success': True})
    except Ingredient.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Ингредиент не найден'}, status=404)