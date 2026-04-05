import uuid

from django.db import models
from django.contrib.auth.models import User


# Create your models here.
class Product(models.Model):
    name = models.CharField(max_length=255, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.name


class Ingredient(models.Model):
    name = models.CharField(max_length=255, unique=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=50)

    def __str__(self) -> str:
        return self.name


class RecipeItem(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="recipe_items")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE, related_name="recipe_items")
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ("product", "ingredient")

class Profile(models.Model):
    user = models.OneToOneField(to=User, on_delete=models.CASCADE)
    name = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    balance = models.DecimalField(max_digits=10, decimal_places=2,  default=0)
    def __str__(self):
        return self.user.username

    def update_balance(self, money):
        self.balance += money
        self.save()


class OrderItem(models.Model):
    product_name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    order = models.ForeignKey('Orders', on_delete=models.CASCADE, related_name='items')
    def __str__(self):
        return f"Продукт {self.id} - {self.product_name}"


class Orders(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    STATUS_CHOICES = [
        ('new', 'new'),
        ('inProgress', 'inProgress'),
        ('ready', 'ready'),
        ('completed', 'completed'),
        ('cancelled', 'cancelled'),
    ]

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    profile = models.IntegerField()
    def __str__(self):
        return f"Заказ {self.id} - {self.order_number}"

    def calculate_total(self):
        """Метод для подсчета общей суммы заказа"""
        total = sum(item.price for item in self.items.all())
        return total