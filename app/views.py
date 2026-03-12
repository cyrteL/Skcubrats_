from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import RegisterUserForm


def index_page(request):
    return render(request, "pages/index.html")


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
