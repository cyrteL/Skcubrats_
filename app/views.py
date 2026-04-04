from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.models import User
from app.models import Profile
from django.http import JsonResponse, HttpResponse
from django.shortcuts import get_object_or_404
from app.models import *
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

def order_handler(request):
    username= request.GET.get('username', '')
    product_id = request.GET.get('product_id', '')
    price = 0
    name = ''
    for id in product_id.split(','):
        product = Product.objects.get(id=id)
        product_name = product.name
        profile = Profile.objects.get(user__username=username)
        price += product.price
        name += ', ' + product.name
    order = Orders.objects.create(
        profile=profile,
        product_name=name[1:],
        price=price,
    )
    return JsonResponse({
        'status': 'success',
        'order_id': order.id,
        'message': 'Order created successfully'
    }, status=200)
