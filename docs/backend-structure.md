# Backend Structure

## Directory Layout

```
backend/
├── .env                                  # Environment variables (gitignored)
├── manage.py                             # Django CLI entry point
├── linkedin_publisher_backend/           # Django project package
│   ├── __init__.py                       # Celery app import
│   ├── settings.py                       # Project configuration
│   ├── urls.py                           # Root URL routing
│   ├── wsgi.py                           # WSGI entry point (deployment)
│   ├── asgi.py                           # ASGI entry point (async)
│   └── celery.py                         # Celery app setup
├── linkedin_integration/                 # Django app: LinkedIn OAuth & publishing
│   ├── __init__.py
│   ├── admin.py                          # Django admin config
│   ├── apps.py                           # App config
│   ├── models.py                         # Database models
│   ├── views.py                          # API views
│   ├── tests.py                          # Unit tests
│   └── migrations/                       # Database migrations
└── rpvenv/                               # Pre-existing virtual env (keep as-is)
```

---

## `manage.py`

**Purpose:** Entry point for all Django CLI commands (runserver, migrate, shell, etc.).

```python
#!/usr/bin/env python
import os
import sys

def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'linkedin_publisher_backend.settings')
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)

if __name__ == '__main__':
    main()
```

**Key detail:** Before anything else runs, it sets `DJANGO_SETTINGS_MODULE` so Django knows where the settings live.

---

## `linkedin_publisher_backend/` — Project Package

This is the **Django project configuration** package. It does not contain business logic — it wires everything together.

### `settings.py`

**Role:** Central configuration for the entire Django application.

**What it configures:**

| Section | Details |
|---|---|
| **Environment** | Loads `.env` via `python-dotenv`. All secrets come from environment variables. |
| **Installed Apps** | Django built-ins + `rest_framework`, `corsheaders`, `linkedin_integration` |
| **Middleware** | `CorsMiddleware` is placed early in the stack (before `CommonMiddleware`) so CORS headers are applied before other processing. |
| **CORS** | Allows only `http://localhost:5173` (Vite dev server). Credentials (cookies) allowed. |
| **Database** | PostgreSQL connection configured from `.env` vars. |
| **REST Framework** | Default auth: SessionAuthentication + BasicAuthentication. Default permission: IsAuthenticated. |
| **Celery** | Broker and result backend both use Redis. Serialization is JSON. |

**Why CORS is configured this way:**
- The React frontend runs on port 5173, Django on port 8000 — these are different origins.
- `CorsMiddleware` must be placed **before** `CommonMiddleware` in the middleware list to ensure CORS headers are present on error responses too.

**Why `ALLOWED_HOSTS = ['*']`:**
- Safe for development. In production, this should be locked down to your actual domain(s).

### `urls.py`

**Current state:** Only includes Django admin at `/admin/`.

```python
urlpatterns = [
    path('admin/', admin.site.urls),
]
```

**How to add new routes:**
1. Create a `urls.py` inside your app (e.g., `linkedin_integration/urls.py`).
2. Use `include()` in the root `urls.py`.

### `wsgi.py` & `asgi.py`

**Purpose:** Entry points for production web servers.

- **WSGI** (`wsgi.py`) — Used by traditional servers like Gunicorn, uWSGI.
- **ASGI** (`asgi.py`) — Used by async servers like Daphne, Uvicorn (if you ever need WebSockets or async views).

Both just set `DJANGO_SETTINGS_MODULE` and create the application object.

### `celery.py`

**Purpose:** Creates the Celery application instance and auto-discovers tasks.

```python
app = Celery('linkedin_publisher_backend')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
```

- `namespace='CELERY'` means Celery reads settings prefixed with `CELERY_` (e.g., `CELERY_BROKER_URL`).
- `autodiscover_tasks()` finds `tasks.py` files in all installed apps.

### `__init__.py`

Ensures Celery is loaded when Django starts:

```python
from .celery import app as celery_app
__all__ = ('celery_app',)
```

This is a Django convention — importing the project package triggers Celery setup.

---

## `linkedin_integration/` — Django App

**Purpose:** Handles LinkedIn OAuth authentication and posting to LinkedIn.

*This app is currently in its scaffold state — the next phase of development will add models, views, serializers, tasks, and URLs here.*

### `apps.py`

```python
class LinkedinIntegrationConfig(AppConfig):
    name = 'linkedin_integration'
```

Registers the app with Django. The app label is `linkedin_integration`.

### Key files (future development):

| File | Purpose |
|---|---|
| `models.py` | LinkedInUser, LinkedInPost, etc. |
| `views.py` | API views for OAuth callback, posting |
| `serializers.py` | DRF serializers (create when needed) |
| `tasks.py` | Celery tasks for async publishing |
| `urls.py` | App-specific URL patterns |
| `admin.py` | Admin interface registration |

---

## Configuration Flow

```mermaid
graph LR
    A[.env file] -->|load_dotenv| B[settings.py]
    B -->|os.getenv| C[DATABASES]
    B -->|os.getenv| D[CELERY_*]
    B -->|os.getenv| E[SECRET_KEY]
    B -->|os.getenv| F[DEBUG]
    B -->|INSTALLED_APPS| G[Apps loaded]
    G -->|autodiscover_tasks| H[Celery tasks found]
```

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| Django | 6.0.7 | Web framework |
| djangorestframework | 3.17.1 | REST API framework |
| psycopg2-binary | 2.9.12 | PostgreSQL adapter |
| celery | 5.6.3 | Async task queue |
| redis | 8.0.1 | Redis client (Celery broker) |
| python-dotenv | 1.2.2 | Load `.env` into `os.environ` |
| cryptography | 49.0.0 | Fernet encryption for tokens |
| django-cors-headers | 4.9.0 | CORS headers for cross-origin requests |

---

## Migrations

Migrations are stored in `linkedin_integration/migrations/`.

```bash
# Create a new migration after changing models
..\.venv\Scripts\python.exe manage.py makemigrations

# Apply migrations to the database
..\.venv\Scripts\python.exe manage.py migrate
```

---

## Running Tests

```bash
cd backend
..\.venv\Scripts\python.exe manage.py test linkedin_integration
```
