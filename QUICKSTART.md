# Швидкий старт - Spasinnya Food System v0.2.0

## Крок 1: Встановлення залежностей

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# або venv\Scripts\activate для Windows

pip install -r requirements.txt
```

## Крок 2: Налаштування середовища

```bash
# Створити .env файл
cp .env.example .env

# Редагувати .env (опціонально)
nano .env
```

**Важливо для production**: Змініть `ADMIN_USERNAME`, `ADMIN_PASSWORD` та `SECRET_KEY`!

## Крок 3: Ініціалізація системи

```bash
cd src
python init_system.py
```

Це створить:
- ✅ База даних (SQLite)
- ✅ Таблиці
- ✅ Ролі (admin, manager, cashier, cook, waiter)
- ✅ Адмін користувача (з .env)

## Крок 4: Завантаження тестових даних меню (опціонально)

```bash
python fake/load_menu.py
```

Це додасть:
- ✅ 6 категорій страв
- ✅ 25 українських страв

## Крок 5: Запуск сервера

```bash
# З папки src/
python main.py

# Або через uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Крок 6: Перевірка роботи

1. **API Documentation**: http://localhost:8000/docs
2. **ReDoc**: http://localhost:8000/redoc
3. **Root**: http://localhost:8000/

## Тестування API

### 1. Авторизація

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"
```

Отримаєте:
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

### 2. Отримати меню

```bash
curl -X GET "http://localhost:8000/api/menu/categories" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 3. Отримати страви

```bash
curl -X GET "http://localhost:8000/api/menu/items?available_only=true" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. Створити замовлення

```bash
curl -X POST "http://localhost:8000/api/orders" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"menu_item_id": 1, "quantity": 2},
      {"menu_item_id": 3, "quantity": 1}
    ],
    "notes": "Без цибулі, будь ласка"
  }'
```

## Ролі та доступ

| Роль | Доступ |
|------|--------|
| **admin** | Повний доступ до всього |
| **manager** | Управління меню, замовлення, користувачі |
| **cashier** | Створення замовлень, оплата |
| **cook** | Перегляд замовлень для кухні |
| **waiter** | Перегляд замовлень для обслуговування |

## Структура API

### Модуль адміністрування
- `/api/auth/*` - Авторизація
- `/api/users/*` - Користувачі
- `/api/roles/*` - Ролі

### Модуль POS (v0.2.0)
- `/api/menu/categories/*` - Категорії меню
- `/api/menu/items/*` - Страви меню
- `/api/orders/*` - Замовлення
- `/api/orders/{id}/payment` - Оплата
- `/api/orders/{id}/receipt` - Чеки

## Документація

- **Frontend Integration**: `docs/integrations/`
  - `api-overview.md` - Загальний огляд
  - `api-authentication.md` - Авторизація
  - `api-menu.md` - API меню
  - `api-orders.md` - API замовлень
  - `typescript-types.md` - TypeScript типи

- **Backend Documentation**: `docs/`
  - `README.md` - Головна сторінка
  - `CHANGELOG.md` - Історія версій
  - `initialization.md` - Ініціалізація системи
  - `POS_IMPLEMENTATION_REPORT.md` - Звіт про POS модуль

## Troubleshooting

### База даних не створюється
```bash
# Видалити стару БД
rm src/data/spasinnya.db

# Запустити ініціалізацію знову
python src/init_system.py
```

### Помилка імпорту модулів
```bash
# Переконайтесь що запускаєте з правильної директорії
cd backend  # Не з backend/src!
python src/main.py
```

### Тести не працюють
```bash
# Переконайтесь що віртуальне середовище активоване
source venv/bin/activate

# Встановіть pytest якщо потрібно
pip install pytest pytest-asyncio httpx

# Запустіть тести
python -m pytest src/test/ -v
```

## Корисні команди

```bash
# Перевірити версію
python -c "from src.config import settings; print(f'Version: {settings.app_version}')"

# Список всіх маршрутів
python -c "from src.main import app; routes = [r.path for r in app.routes if hasattr(r, 'path')]; print('\n'.join(sorted(routes)))"

# Перевірити з'єднання з БД
python -c "from src.data.database import async_session_maker; import asyncio; asyncio.run(async_session_maker().__aenter__()); print('✓ Database connection OK')"
```

## Підтримка

Для питань та проблем дивіться:
- `docs/README.md` - Повна документація
- `docs/initialization.md` - Детальна інформація про ініціалізацію
- GitHub Issues (якщо є репозиторій)
│   ├── init_db.py           # Ініціалізація БД
│   └── create_admin.py      # Створення адміна
├── requirements.txt
├── .env.example
├── .env
└── README.md
```

### Створені компоненти:

✅ **База даних**:
   - SQLAlchemy моделі (User, Role)
   - Many-to-many відносини користувачів і ролей
   - Async підтримка через aiosqlite

✅ **API Endpoints**:
   - POST /api/auth/login - Аутентифікація
   - GET /api/auth/me - Поточний користувач
   - CRUD /api/users - Управління користувачами
   - CRUD /api/roles - Управління ролями

✅ **Безпека**:
   - JWT токени для аутентифікації
   - Хешування паролів через bcrypt
   - Role-based access control (RBAC)

✅ **Валідація даних**:
   - Pydantic схеми для всіх ендпоінтів
   - Email валідація
   - Типізація через type hints

### Запуск проекту:

1. **Запустити сервер**:
```bash
cd src
python main.py
```

Сервер запуститься на http://localhost:8000

2. **Відкрити документацію API**:
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

3. **Створити адміністратора**:
Через Swagger UI або curl:

```bash
# Створити роль admin
curl -X POST "http://localhost:8000/api/roles" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "admin",
    "description": "Адміністратор системи"
  }'

# Створити користувача admin
curl -X POST "http://localhost:8000/api/users" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "email": "admin@mdc.local",
    "password": "admin123",
    "full_name": "System Administrator",
    "role_ids": [1]
  }'
```

### Використання API:

1. **Отримати токен**:
```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"
```

2. **Використовувати токен для інших запитів**:
```bash
curl -X GET "http://localhost:8000/api/auth/me" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### Що далі:

- [ ] Створити початкові дані через Swagger UI
- [ ] Розробити модуль роздрібного продажу
- [ ] Додати компонент обліку харчування
- [ ] Реалізувати модуль подій/заходів
- [ ] Додати управління меню
- [ ] Створити складський облік

### Примітки:

- Всі паролі хешуються через bcrypt
- JWT токени мають термін дії 30 хвилин
- База даних SQLite зберігається в src/data/mdc.db
- Всі API endpoints задокументовані через FastAPI
- Підтримується CORS для frontend інтеграції

Проект успішно створено та готовий до розробки! 🎉
