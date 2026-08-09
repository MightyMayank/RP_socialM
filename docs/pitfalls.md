# Common Pitfalls & Troubleshooting

A collection of issues future developers might run into and how to avoid or fix them.

---

## Environment & Setup

### "django.core.exceptions.ImproperlyConfigured" — Secret key missing

**Cause:** The `.env` file doesn't exist or doesn't contain `SECRET_KEY`.

**Fix:**
```powershell
# Ensure backend/.env exists and has SECRET_KEY set
Get-Content backend\.env | Select-String "SECRET_KEY"
```

### "FATAL: database "linkedin_publisher_db" does not exist"

**Cause:** PostgreSQL is running but the database hasn't been created.

**Fix:**
```powershell
psql -U postgres -c "CREATE DATABASE linkedin_publisher_db;"
```

### "connection to server on socket ... failed"

**Cause:** PostgreSQL is not running.

**Fix (Windows):**
```powershell
# Check if PostgreSQL service is running
Get-Service postgresql*
Start-Service postgresql-x64-16   # or your version
```

### "django.db.utils.OperationalError: could not connect to server"

**Cause:** Incorrect database credentials in `.env`.

**Fix:** Verify `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` match your PostgreSQL configuration.

---

## Virtual Environment

### "ModuleNotFoundError: No module named 'django'"

**Cause:** The virtual environment is not activated, or dependencies aren't installed.

**Fix:**
```powershell
# Activate venv
.venv\Scripts\Activate.ps1

# Or use the full path
..\.venv\Scripts\python.exe manage.py runserver

# Reinstall if needed
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Using wrong Python interpreter

**Symptom:** `python manage.py runserver` fails with `ModuleNotFoundError` even though you installed packages.

**Fix:** Always use the venv's Python explicitly:
```powershell
..\.venv\Scripts\python.exe manage.py <command>
```

### Virtual environment created with different Python version

If you upgrade Python, recreate the venv:
```powershell
Remove-Item -Recurse -Force .venv
python -m venv .venv
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## CORS Issues

### "Access to fetch at 'http://localhost:8000/...' from origin 'http://localhost:5173' has been blocked by CORS policy"

**Cause:** Either `CORS_ALLOWED_ORIGINS` is misconfigured, or `CorsMiddleware` is in the wrong position in the middleware list.

**Fix:**
1. Check `settings.py`:
   ```python
   CORS_ALLOWED_ORIGINS = ['http://localhost:5173']
   ```
2. Ensure `CorsMiddleware` is **before** `CommonMiddleware`:
   ```python
   MIDDLEWARE = [
       ...
       'corsheaders.middleware.CorsMiddleware',
       'django.middleware.common.CommonMiddleware',
       ...
   ]
   ```

### CORS errors only on some endpoints

**Cause:** Django is returning an error response before the CORS middleware processes it. Make sure `CorsMiddleware` is the **first** middleware in the list.

---

## Celery

### "celery.exceptions.OperationalError: connection refused"

**Cause:** Redis is not running.

**Fix:**
```powershell
# Start Redis (Windows — if using WSL)
wsl redis-server

# Or if using Docker
docker run -d -p 6379:6379 redis:7
```

### Celery can't find tasks

**Cause:** Tasks are imported before Django is fully loaded.

**Fix:**
1. Ensure `linkedin_publisher_backend/__init__.py` imports Celery:
   ```python
   from .celery import app as celery_app
   ```
2. Ensure tasks are in `tasks.py` inside a registered app.
3. Verify the app runs `autodiscover_tasks()`.

### Task runs twice

**Cause:** Celery beat + duplicate workers, or tasks are retried on failure without proper idempotency.

**Fix:** Use `task_reject_on_worker_lost = True` and ensure tasks are idempotent.

---

## LinkedIn API

### "Invalid redirect_uri" error during OAuth

**Cause:** The redirect URI in the LinkedIn app settings doesn't exactly match `LINKEDIN_REDIRECT_URI` in `.env`.

**Fix:**
1. Go to https://www.linkedin.com/developers/apps
2. Navigate to your app → **Auth** → **Authorized redirect URLs for your app**.
3. Ensure the URL exactly matches, including `http://` vs `https://` and trailing slashes.

### "Scope not approved" error

**Cause:** The LinkedIn app doesn't have the required products enabled.

**Fix:** In your LinkedIn developer app, go to **Products** and add:
- **Sign In with LinkedIn** (for `openid`, `profile`, `email`)
- **Share on LinkedIn** (for `w_member_social`)

### Access token expired

LinkedIn access tokens expire after 60 days. The Celery task `refresh_linkedin_token` (planned) handles refreshing.

**Manual fix:** Disconnect and reconnect LinkedIn:
```http
DELETE /api/linkedin/disconnect/
GET /auth/linkedin/login/
```

---

## Encryption

### "cryptography.fernet.InvalidToken" error

**Cause:** The `FIELD_ENCRYPTION_KEY` in `.env` was changed after tokens were encrypted. Fernet cannot decrypt with a different key.

**Fix:** If this happens in development, delete the affected records and reconnect LinkedIn:
```python
# Shell: Delete all LinkedInUser records
python manage.py shell
>>> from linkedin_integration.models import LinkedInUser
>>> LinkedInUser.objects.all().delete()
```

**Prevention:** Never change the encryption key in an environment where tokens are already stored.

### How to generate a new encryption key

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

---

## Migrations

### "django.db.migrations.exceptions.InconsistentMigrationHistory"

**Cause:** Migration conflicts — usually after pulling new code with existing migrations.

**Fix:**
```bash
# Fake the latest migration
python manage.py migrate --fake linkedin_integration
```

### "No changes detected" when running makemigrations

**Cause:** Django didn't detect any model changes, or the app isn't in `INSTALLED_APPS`.

**Fix:**
1. Verify `linkedin_integration` is in `INSTALLED_APPS`.
2. Verify your model changes are actually different from the database state.
3. Use `python manage.py makemigrations linkedin_integration` (explicit app name).

---

## Frontend

### Tailwind styles not applying

**Cause:** Tailwind CSS v4 requires the `@import "tailwindcss"` directive in `index.css`.

**Fix:** Check `src/index.css` contains:
```css
@import "tailwindcss";
```

### Vite dev server can't connect to Django API

**Symptom:** `net::ERR_CONNECTION_REFUSED` when the frontend tries to call the API.

**Fix:** Ensure Django is running on port 8000:
```powershell
..\.venv\Scripts\python.exe manage.py runserver
```

---

## Git

### Accidentally committed `.env` file

**Fix:**
```bash
# Remove from tracking but keep locally
git rm --cached backend/.env
echo ".env" >> .gitignore
git add .gitignore
git commit -m "Remove .env from tracking"
```

### Large files in node_modules committed

`.gitignore` should already exclude `node_modules`.
If not:
```bash
echo "RP_socialmedia/node_modules/" >> .gitignore
git rm -r --cached RP_socialmedia/node_modules/
```

---

## Windows-Specific Issues

| Issue | Fix |
|---|---|
| `activate.ps1` cannot be loaded because execution policy | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| Redis not available on Windows | Use WSL2: `wsl --install -d Ubuntu` then `sudo apt install redis` |
| `celery` command not found | Use full path: `..\.venv\Scripts\celery.exe -A linkedin_publisher_backend worker -l info` |
| PostgreSQL service won't start | Check Windows Services (`services.msc`) → find PostgreSQL → Start |
