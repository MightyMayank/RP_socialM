# Deployment

> **Status:** Development phase. Deployment instructions below are for reference and will be refined as the project matures.

---

## Build Steps

### Frontend

```bash
cd RP_socialmedia
npm install
npm run build
```

Output goes to `RP_socialmedia/dist/`. These are static files that can be served by any web server (Nginx, Apache, or Django itself).

### Backend

```bash
cd backend
..\.venv\Scripts\python.exe manage.py collectstatic
..\.venv\Scripts\python.exe manage.py migrate
```

`collectstatic` gathers all static files into the directory specified by `STATIC_ROOT` in settings.

---

## Production Checklist

### 1. Environment Variables

Set these in your production environment (not `.env` — use your hosting provider's secrets manager):

| Variable | Production Value |
|---|---|
| `SECRET_KEY` | A **new** random key (never reuse the dev key) |
| `DEBUG` | `False` |
| `DB_NAME` | Production database name |
| `DB_USER` | Production database user |
| `DB_PASSWORD` | Strong, unique password |
| `DB_HOST` | Database server hostname |
| `DB_PORT` | `5432` |
| `LINKEDIN_CLIENT_ID` | LinkedIn app client ID |
| `LINKEDIN_CLIENT_SECRET` | LinkedIn app client secret |
| `LINKEDIN_REDIRECT_URI` | Production callback URL |
| `FIELD_ENCRYPTION_KEY` | **New** key (never reuse the dev key) |
| `REDIS_URL` | Production Redis URL |

### 2. Django Settings Changes

Before deploying, modify `settings.py`:

```python
# Lock down allowed hosts
ALLOWED_HOSTS = ['your-domain.com', 'www.your-domain.com']

# Set CORS to production frontend URL
CORS_ALLOWED_ORIGINS = [
    'https://your-domain.com',
]

# Use secure cookies
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Redirect HTTP → HTTPS
SECURE_SSL_REDIRECT = True
```

### 3. Database

Ensure PostgreSQL is running and accessible. Run migrations:

```bash
python manage.py migrate
```

### 4. Static Files

```bash
python manage.py collectstatic --noinput
```

Configure your web server to serve files from `STATIC_ROOT`.

### 5. Celery

Start Celery worker as a daemon:

```bash
celery -A linkedin_publisher_backend worker -l info --detach
```

Or use a process manager like **Supervisor**:

```ini
[program:celery]
command=/path/to/.venv/bin/celery -A linkedin_publisher_backend worker -l info
directory=/path/to/backend
user=www-data
autostart=true
autorestart=true
```

---

## Deployment Options

### Option A: Traditional Server (Linux VPS)

| Component | Recommended |
|---|---|
| Web server | Nginx (reverse proxy to Gunicorn) |
| Application server | Gunicorn (WSGI) |
| Database | PostgreSQL |
| Task queue | Redis + Celery |
| Process manager | Supervisor |
| Domain | Cloudflare / Namecheap |

**Nginx config snippet:**
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /static/ {
        alias /path/to/backend/staticfiles/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Option B: Docker (Future)

*Coming soon — Dockerfile and docker-compose.yml*

---

## Environment Promotion

```mermaid
graph LR
    Dev["Development<br/>localhost:8000"] -->|merge PR| Staging["Staging<br/>staging.example.com"]
    Staging -->|release| Prod["Production<br/>example.com"]
```

- **Dev:** Local machine. `.env` with `DEBUG=True`.
- **Staging:** Mirrors production. Used for testing with real LinkedIn API.
- **Production:** Live. `DEBUG=False`. Separate LinkedIn app credentials.

---

## Monitoring

- **Celery task failures** — Monitor via Django admin or a logging service (Sentry, Datadog).
- **LinkedIn API rate limits** — Track in logs. Implement backoff/retry in Celery tasks.
- **Token expiry** — Set up a periodic Celery beat task to refresh tokens before expiry.

---

## Rollback

### Database Rollback

```bash
python manage.py migrate linkedin_integration 0001_previous_migration
```

### Frontend Rollback

Redeploy the previous build artifact or revert the frontend code and rebuild.

### Full Rollback

1. Revert code to the previous working commit:
   ```bash
   git revert HEAD
   git push
   ```
2. Re-run migrations if needed (migrate backward).
3. Redeploy.
