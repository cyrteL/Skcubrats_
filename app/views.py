from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.models import User
from app.models import Profile

from .forms import RegisterUserForm
from .models import Product

def index_page(request):
    return render(request, "pages/index.html")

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
