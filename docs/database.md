# Database

> **Status:** No migrations have been created yet. The models described below are planned. Tables will be created once `python manage.py makemigrations && python manage.py migrate` is run.

## Database Technology

**PostgreSQL** is used as the primary database. The connection is configured via environment variables in `backend/.env`:

```
DB_NAME=linkedin_publisher_db
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
```

**Why PostgreSQL instead of SQLite?**
- PostgreSQL supports JSON fields natively (useful for per-platform data and media arrays).
- Better concurrency handling for Celery workers reading/writing simultaneously.
- Production-ready — no need to switch databases for deployment.
- Supports encrypted connections (SSL).

---

## Current Database Configuration

In `backend/linkedin_publisher_backend/settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'linkedin_publisher_db'),
        'USER': os.getenv('DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DB_PASSWORD', 'postgres'),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}
```

Each value defaults to a development-friendly fallback if the environment variable isn't set.

---

## Planned Models

### Entity Relationship Diagram

```mermaid
erDiagram
    User ||--o{ LinkedInUser : has
    User ||--o{ LinkedInPost : creates
    LinkedInUser ||--o{ LinkedInPost : posts-via

    User {
        int id PK
        string username
        string password
        string email
    }

    LinkedInUser {
        int id PK
        int user_id FK
        string linkedin_user_id
        text access_token "encrypted"
        text refresh_token "encrypted, nullable"
        datetime token_expires_at
        string profile_picture "nullable"
        string headline "nullable"
        datetime created_at
        datetime updated_at
    }

    LinkedInPost {
        int id PK
        int user_id FK
        int linkedin_user_id FK
        text content
        json media_urls "nullable"
        datetime posted_at "nullable"
        string status "draft|queued|published|failed"
        string linkedin_post_id "nullable"
        text error_message "nullable"
        string celery_task_id "nullable"
        datetime created_at
        datetime updated_at
    }
```

### `LinkedInUser`

| Field | Type | Constraints | Description |
|---|---|---|---|
| `user` | OneToOneField | `on_delete=CASCADE` | Links to Django's built-in `auth.User` |
| `linkedin_user_id` | CharField | `max_length=255`, `unique=True` | LinkedIn's `sub` claim from OAuth |
| `access_token` | TextField | — | Fernet-encrypted LinkedIn access token |
| `refresh_token` | TextField | `null=True, blank=True` | Fernet-encrypted refresh token (if provided) |
| `token_expires_at` | DateTimeField | `null=True, blank=True` | When the access token expires |
| `profile_picture` | URLField | `null=True, blank=True` | LinkedIn profile image URL |
| `headline` | CharField | `max_length=255`, `null=True, blank=True` | User's LinkedIn headline |
| `created_at` | DateTimeField | `auto_now_add=True` | Auto-set on creation |
| `updated_at` | DateTimeField | `auto_now=True` | Auto-updated on save |

**Relationships:**
- One-to-One with `User` — each Django user can connect at most one LinkedIn account.
- One-to-Many with `LinkedInPost` — a LinkedIn user can have many posts.

### `LinkedInPost`

| Field | Type | Constraints | Description |
|---|---|---|---|
| `user` | ForeignKey | `on_delete=CASCADE` | The Django user who owns this post |
| `linkedin_user` | ForeignKey | `on_delete=CASCADE` | The LinkedIn account used to publish |
| `content` | TextField | — | The post text/caption |
| `media_urls` | JSONField | `null=True, blank=True` | Array of media URLs (images/video) |
| `posted_at` | DateTimeField | `null=True, blank=True` | When successfully published |
| `status` | CharField | `max_length=20`, `choices=STATUS_CHOICES` | `draft → queued → published / failed` |
| `linkedin_post_id` | CharField | `max_length=255`, `null=True, blank=True` | LinkedIn's post URN after publishing |
| `error_message` | TextField | `null=True, blank=True` | Error details if publishing failed |
| `celery_task_id` | CharField | `max_length=255`, `null=True, blank=True` | Celery task UUID for tracking |
| `created_at` | DateTimeField | `auto_now_add=True` |
| `updated_at` | DateTimeField | `auto_now=True` |

**Status lifecycle:**
```
draft → queued → published
                → failed
```

---

## Migrations

### Commands

```bash
cd backend

# Create migration files after changing models
..\.venv\Scripts\python.exe manage.py makemigrations linkedin_integration

# Apply pending migrations
..\.venv\Scripts\python.exe manage.py migrate

# See which migrations haven't been applied
..\.venv\Scripts\python.exe manage.py showmigrations

# Revert the last migration
..\.venv\Scripts\python.exe manage.py migrate linkedin_integration 0001_previous_migration_name
```

### Migration workflow

1. Edit `models.py` to add/change fields.
2. Run `makemigrations` to generate migration files.
3. Review the generated migration (optional, in `linkedin_integration/migrations/`).
4. Run `migrate` to apply changes to the database.
5. Commit both the model changes and migration files.

---

## Data Flow

```mermaid
sequenceDiagram
    participant User as User
    participant FE as Frontend
    participant API as Django API
    participant DB as PostgreSQL
    participant Worker as Celery Worker

    User->>FE: Fills post form, clicks Share
    FE->>API: POST /api/posts/ (content + media)
    API->>DB: INSERT into LinkedInPost (status=queued)
    API->>API: Enqueue Celery task
    API-->>FE: 202 Accepted { task_id }
    Worker->>DB: Read LinkedInUser (decrypt token)
    Worker->>LI: POST LinkedIn API
    LI-->>Worker: 201 Created { post_urn }
    Worker->>DB: UPDATE LinkedInPost (status=published)
```

---

## Encryption Details

Tokens are encrypted using **Fernet symmetric encryption** from the `cryptography` library.

```python
from cryptography.fernet import Fernet

# Generate a key (one-time setup)
key = Fernet.generate_key()  # b'...base64...'

# Initialize cipher
cipher = Fernet(settings.FIELD_ENCRYPTION_KEY)

# Encrypt before saving
encrypted_token = cipher.encrypt(plaintext_token.encode())

# Decrypt after reading
plaintext_token = cipher.decrypt(encrypted_token).decode()
```

**Security notes:**
- The key (`FIELD_ENCRYPTION_KEY`) is stored in `.env` only — never in code.
- Each environment (dev, staging, production) should have a unique key.
- If the key is lost, existing tokens **cannot** be recovered. Backup `.env` files securely.

---

## Database Setup (First Time)

```bash
# 1. Install PostgreSQL and ensure it's running.
# 2. Create the database:
psql -U postgres -c "CREATE DATABASE linkedin_publisher_db;"

# 3. Run migrations:
cd backend
..\.venv\Scripts\python.exe manage.py migrate
```
