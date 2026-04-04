from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from app.models import Ingredient, Product, RecipeItem


User = get_user_model()


class Command(BaseCommand):
    help = (
        "Заполняет тестовую БД: пользователи, ингредиенты, продукты и рецепты "
        "с подробным выводом в консоль"
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.stats = {
            "created": 0,
            "updated": 0,
            "unchanged": 0,
        }

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write(self.style.NOTICE("=== Запуск заполнения тестовой БД ==="))

        self._create_users()
        ingredients = self._create_ingredients()
        products = self._create_products()
        self._create_recipes(products=products, ingredients=ingredients)

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=== Заполнение завершено ==="))
        self.stdout.write(
            f"CREATED: {self.stats['created']} | "
            f"UPDATED: {self.stats['updated']} | "
            f"UNCHANGED: {self.stats['unchanged']}"
        )

    def _increment_stat(self, state: str) -> None:
        self.stats[state] += 1

    def _log(self, entity: str, state: str, message: str) -> None:
        state_map = {
            "created": self.style.SUCCESS("CREATED"),
            "updated": self.style.WARNING("UPDATED"),
            "unchanged": "UNCHANGED",
        }
        self.stdout.write(f"[{state_map[state]}] {entity}: {message}")
        self._increment_stat(state)

    def _apply_updates(self, instance: Any, fields: dict[str, Any]) -> bool:
        updated = False

        for field_name, new_value in fields.items():
            if getattr(instance, field_name) != new_value:
                setattr(instance, field_name, new_value)
                updated = True

        if updated:
            instance.save(update_fields=list(fields.keys()))

        return updated

    def _create_users(self) -> None:
        self.stdout.write("")
        self.stdout.write(self.style.NOTICE("=== Пользователи ==="))

        users_data = [
            {
                "username": "admin_test",
                "email": "admin@test.com",
                "password": "Admin12345",
                "is_staff": True,
                "is_superuser": True,
            },
            {
                "username": "barista_test",
                "email": "barista@test.com",
                "password": "Barista12345",
                "is_staff": True,
                "is_superuser": False,
            },
            {
                "username": "user_test",
                "email": "user@test.com",
                "password": "User12345",
                "is_staff": False,
                "is_superuser": False,
            },
        ]

        for user_data in users_data:
            username = user_data["username"]
            raw_password = user_data["password"]

            defaults = {
                "email": user_data["email"],
                "is_staff": user_data["is_staff"],
                "is_superuser": user_data["is_superuser"],
            }

            user, created = User.objects.get_or_create(
                username=username,
                defaults=defaults,
            )

            if created:
                user.set_password(raw_password)
                user.save(update_fields=["password"])

                self._log(
                    entity="User",
                    state="created",
                    message=(
                        f"username={user.username}, email={user.email}, "
                        f"is_staff={user.is_staff}, is_superuser={user.is_superuser}, "
                        f"password={raw_password}"
                    ),
                )
                continue

            updated = self._apply_updates(user, defaults)

            if updated:
                self._log(
                    entity="User",
                    state="updated",
                    message=(
                        f"username={user.username}, email={user.email}, "
                        f"is_staff={user.is_staff}, is_superuser={user.is_superuser}, "
                        f"password={raw_password} (не изменялся автоматически)"
                    ),
                )
            else:
                self._log(
                    entity="User",
                    state="unchanged",
                    message=(
                        f"username={user.username}, email={user.email}, "
                        f"is_staff={user.is_staff}, is_superuser={user.is_superuser}, "
                        f"password={raw_password} (уже существует)"
                    ),
                )

    def _create_ingredients(self) -> dict[str, Ingredient]:
        self.stdout.write("")
        self.stdout.write(self.style.NOTICE("=== Ингредиенты ==="))

        ingredients_data = [
            {
                "name": "Кофейные зёрна",
                "quantity": Decimal("5000.00"),
                "unit": "г",
            },
            {
                "name": "Молоко",
                "quantity": Decimal("10000.00"),
                "unit": "мл",
            },
        ]

        ingredients: dict[str, Ingredient] = {}

        for item in ingredients_data:
            ingredient, created = Ingredient.objects.get_or_create(
                name=item["name"],
                defaults={
                    "quantity": item["quantity"],
                    "unit": item["unit"],
                },
            )

            if created:
                self._log(
                    entity="Ingredient",
                    state="created",
                    message=(
                        f"name={ingredient.name}, quantity={ingredient.quantity}, "
                        f"unit={ingredient.unit}"
                    ),
                )
            else:
                updated = self._apply_updates(
                    ingredient,
                    {
                        "quantity": item["quantity"],
                        "unit": item["unit"],
                    },
                )

                if updated:
                    self._log(
                        entity="Ingredient",
                        state="updated",
                        message=(
                            f"name={ingredient.name}, quantity={ingredient.quantity}, "
                            f"unit={ingredient.unit}"
                        ),
                    )
                else:
                    self._log(
                        entity="Ingredient",
                        state="unchanged",
                        message=(
                            f"name={ingredient.name}, quantity={ingredient.quantity}, "
                            f"unit={ingredient.unit}"
                        ),
                    )

            ingredients[ingredient.name] = ingredient

        return ingredients

    def _create_products(self) -> dict[str, Product]:
        self.stdout.write("")
        self.stdout.write(self.style.NOTICE("=== Продукты ==="))

        products_data = [
            {
                "name": "Капучино",
                "price": Decimal("4.50"),
                "is_active": True,
                "description": "Эспрессо с молоком и молочной пеной",
            },
            {
                "name": "Латте",
                "price": Decimal("5.00"),
                "is_active": True,
                "description": "Мягкий кофейный напиток с большим количеством молока",
            },
        ]

        products: dict[str, Product] = {}

        for item in products_data:
            product, created = Product.objects.get_or_create(
                name=item["name"],
                defaults={
                    "price": item["price"],
                    "is_active": item["is_active"],
                    "description": item["description"],
                },
            )

            if created:
                self._log(
                    entity="Product",
                    state="created",
                    message=(
                        f"name={product.name}, price={product.price}, "
                        f"is_active={product.is_active}, description={product.description}"
                    ),
                )
            else:
                updated = self._apply_updates(
                    product,
                    {
                        "price": item["price"],
                        "is_active": item["is_active"],
                        "description": item["description"],
                    },
                )

                if updated:
                    self._log(
                        entity="Product",
                        state="updated",
                        message=(
                            f"name={product.name}, price={product.price}, "
                            f"is_active={product.is_active}, description={product.description}"
                        ),
                    )
                else:
                    self._log(
                        entity="Product",
                        state="unchanged",
                        message=(
                            f"name={product.name}, price={product.price}, "
                            f"is_active={product.is_active}, description={product.description}"
                        ),
                    )

            products[product.name] = product

        return products

    def _create_recipes(
        self,
        products: dict[str, Product],
        ingredients: dict[str, Ingredient],
    ) -> None:
        self.stdout.write("")
        self.stdout.write(self.style.NOTICE("=== Рецепты ==="))

        recipes = {
            "Капучино": [
                ("Кофейные зёрна", Decimal("18.00")),
                ("Молоко", Decimal("150.00")),
            ],
            "Латте": [
                ("Кофейные зёрна", Decimal("18.00")),
                ("Молоко", Decimal("200.00")),
            ],
        }

        for product_name, recipe_items in recipes.items():
            product = products[product_name]

            for ingredient_name, amount in recipe_items:
                ingredient = ingredients[ingredient_name]

                recipe_item, created = RecipeItem.objects.get_or_create(
                    product=product,
                    ingredient=ingredient,
                    defaults={"amount": amount},
                )

                if created:
                    self._log(
                        entity="RecipeItem",
                        state="created",
                        message=(
                            f"product={product.name}, ingredient={ingredient.name}, "
                            f"amount={recipe_item.amount}"
                        ),
                    )
                else:
                    updated = self._apply_updates(
                        recipe_item,
                        {"amount": amount},
                    )

                    if updated:
                        self._log(
                            entity="RecipeItem",
                            state="updated",
                            message=(
                                f"product={product.name}, ingredient={ingredient.name}, "
                                f"amount={recipe_item.amount}"
                            ),
                        )
                    else:
                        self._log(
                            entity="RecipeItem",
                            state="unchanged",
                            message=(
                                f"product={product.name}, ingredient={ingredient.name}, "
                                f"amount={recipe_item.amount}"
                            ),
                        )
