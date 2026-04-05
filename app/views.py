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

    context = {
        "user": user,
        "profile": profile,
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
    order.calculate_total()
    return JsonResponse({
        'status': 'success',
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