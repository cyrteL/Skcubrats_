"""
URL configuration for CoffeeProject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""


from django.contrib import admin
from django.urls import path, include

from app.views import *

urlpatterns = [
    path('', index_page, name='index'),
    path('admin/', admin.site.urls, name='admin'),
    path("accounts/", include("django.contrib.auth.urls")),
    path("accounts/register/", register_page, name="register"),
    path("menu/", menu_page, name="menu"),
    path("profile/<str:username>/", profile_page, name="profile"),
    path("api/create/order/", order_handler, name="order_handler"),
    path("staff/", staff_page, name="staff"),
    path("balance/", balance_page, name="balance"),
    path('api/order/<int:order_id>/update-status/', update_order_status, name='update_order_status'),
    path('poll/active-orders/', poll_active_orders, name='poll_active_orders'),
    path('poll/completed-orders/', poll_completed_orders, name='poll_completed_orders'),
    path('poll/user-orders/', poll_user_orders, name='poll_user_orders'),
    path('staff/ingredients/', staff_ingredients_page, name='ingredients'),
    path('api/ingredients/', get_ingredients, name='get_ingredients'),
    path('api/ingredient/create/', create_ingredient, name='create_ingredient'),
    path('api/ingredient/<int:ingredient_id>/update/', update_ingredient, name='update_ingredient'),
    path('api/ingredient/<int:ingredient_id>/delete/', delete_ingredient, name='delete_ingredient'),
    ]