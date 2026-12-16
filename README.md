# Технології розроблення серверних компонентів
### Лабораторна робота 3
### RESTful API обліку витрат із PostgreSQL, ORM та міграціями
Виконав: Шкурлатівський Денис ІО-46

Серверний застосунок на базі **Python (Flask)** із персистентним збереженням даних у **PostgreSQL**, об’єктно-реляційним відображенням (**SQLAlchemy ORM**), міграціями схеми БД (**Alembic**), валідацією даних та DTO (**Marshmallow**) і колекцією запитів **Bruno**.

---

## Індивідуальне завдання

Номер індивідуального варіанта обчислюється за формулою:

`V = (N mod 3) + 1`

де N - порядковий номер студента у списку групи.

Для N = 19:

`V = (19 mod 3) + 1 = 2`

### Варіант 2 - Персональні та глобальні категорії

* **Глобальні категорії** `(user_id = NULL)` видимі усім.
* **Персональні категорії** `(user_id != NULL)` і доступні для перегляду й вибору лише їхньому власникові. Спроба іншого користувача використати чужу персональну категорію відхиляється зі статусом **`403 Forbidden`**.

## Налаштування та локальний запуск

1. **Клонуйте репозиторій та перейдіть у директорію проєкту:**
   ```bash
   git clone https://github.com/IO-46-Shkurlativskiy-Denis/ServComp3.git
   cd ServComp3
   ```

2. **Переконайтеся, що в проєкті є папка міграцій із шаблоном `migrations/script.py.mako` і згенерованою ревізією у `migrations/versions/`. Якщо міграцій у репозиторії ще немає, то їх можна згенерувати:**
   ```bash
   docker compose up -d --build
docker compose exec web alembic revision --autogenerate -m "init"
docker compose exec web alembic upgrade head
   ```

3. **Перевірте, що таблиці створено в PostgreSQL:**
   ```bash
   docker compose exec db psql -U postgres -d expense_db -c "\dt"
   ```
   Під час запуску контейнера `app` скрипт `entrypoint.sh` автоматично очікує готовності PostgreSQL (`service_healthy`), застосовує всі міграції (`flask db upgrade`) та запускає WSGI-сервер Gunicorn на порту `8080`.

4. **Перевірте логи та статус контейнерів:**
   ```bash
   docker compose ps
   docker compose logs -f app
   ```

5. **Зупинка сервісів:**
   * Зупинити контейнери зі збереженням даних у `postgres_data`:
     ```bash
     docker compose down
     ```
   * Зупинити контейнери та повністю очистити базу даних (разом із volume):
     ```bash
     docker compose down -v
     ```

---

### Ендпоінти REST API
#### Користувачі (`User`)

- `POST /user` - створити нового користувача (тіло запиту: `{"name": "ім'я"}`).

- `GET /user/{user_id}` - отримати користувача за його ID.

- `GET /users` - отримати список усіх користувачів.

- `DELETE /user/{user_id}` - видалити користувача за ID.

#### Категорії витрат (`Category`)

- `GET /category` - Отримати глобальні категорії `(user_id = NULL)` або глобальні + персональні при передачі `user_id=<id>`

- `POST /category` - Створити глобальну `({"name": "..."})` або персональну `({"name": "...", "user_id": 1})` категорію.

- `DELETE /category/{category_id}` - видалити категорію за ID.

#### Записи витрат (`Record`)

- `POST /record` - створити новий запис витрати (тіло запиту: `{"user_id": 1, "category_id": 1, "amount": 123.45}`). Поле created_at (ISO-8601) підставляється автоматично.

- `GET /record/{record_id}` - отримати запис витрати за ID.

- `DELETE /record/{record_id}` - видалити запис витрати за ID.

- `GET /record` - фільтрація записів за query-параметрами:

    - `GET /record?user_id=1` - фільтрація за користувачем;

    - `GET /record?category_id=1` - фільтрація за категорією;

    - `GET /record?user_id=1&category_id=1` - комбінована фільтрація;

    - Запит без жодного параметра повертає `400 Bad Request` з JSON-повідомленням про помилку.
    - 
## Тестування в Bruno

1. Відкрийте **Bruno**. 
2. Натисніть **Open Collection** та вкажіть папку `bruno_collection/` з кореня цього репозиторію.
3. У правому верхньому куті оберіть середовище **`Local`** (`baseUrl = http://localhost:8081`).
4. Рекурсивно виконайте запити директорії Expense Tracker API.

![Результат](bruno_result.png)