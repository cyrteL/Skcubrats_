# Coffee Shop Management

Веб-приложение для управления кофейней на Django.  
Проект предназначен для базового учёта меню, ингредиентов и рецептов напитков.

---

## Функционал проекта

- стандартная авторизация Django (регистрация, вход, выход).
- база данных включает модели напитков, ингредиентов и рецептов.
- cкрипт `seed_db` автоматически наполняет проект тестовыми пользователями и данными.

---

## Стек технологий

- Python 3.12+
- Django

---

## Запуск проекта

### 1. Клонирование репозитория

```bash
git clone https://gitlab.informatics.ru/hackathon-2026/web-start-project
cd web-start-project
```

### 2. Создание и активация виртуального окружения

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Применение миграций

```bash
python manage.py migrate
```

### 5. Заполнение базы данных

```bash
python manage.py seed_db
```

### 6. Запуск сервера

```bash
python manage.py runserver
```