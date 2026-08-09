# Setup Guide

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Python | 3.14+ | Should be on your PATH |
| Node.js | 20+ | Needed for the React frontend |
| PostgreSQL | 16+ | Database server running locally or remotely |
| Redis | 7+ | Required for Celery task queue |

---

## Step 1: Clone & Navigate

```bash
git clone <repo-url>
cd RP_socialM
```

---

## Step 2: Backend Setup

### 2.1 Virtual Environment

The project already has a `.venv/` at the root. If you need to recreate it:

```bash
python -m venv .venv
```

### 2.2 Activate Virtual Environment

**Windows (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
.venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

### 2.3 Install Python Dependencies

```bash
pip install -r requirements.txt
```

> If no `requirements.txt` exists yet, install manually:
> ```bash
> pip install django djangorestframework psycopg2-binary celery redis python-dotenv cryptography django-cors-headers
> ```

### 2.4 Configure Environment Variables

Copy the example file and fill in your values:

```bash
cp backend/.env.example backend/.env   # if this file exists
```

Or edit `backend/.env` directly. See [Configuration](#configuration) below.

**Minimum required values:**
| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key. Generate one with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |
| `DEBUG` | `True` for development, `False` for production |
| `DB_NAME` | PostgreSQL database name |
| `DB_USER` | PostgreSQL user |
| `DB_PASSWORD` | PostgreSQL password |
| `DB_HOST` | PostgreSQL host (usually `localhost`) |
| `DB_PORT` | PostgreSQL port (usually `5432`) |
| `LINKEDIN_CLIENT_ID` | From LinkedIn Developer App |
| `LINKEDIN_CLIENT_SECRET` | From LinkedIn Developer App |
| `LINKEDIN_REDIRECT_URI` | OAuth callback URL |
| `FIELD_ENCRYPTION_KEY` | Generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `REDIS_URL` | e.g., `redis://localhost:6379/0` |

### 2.5 Create Database

```bash
# Connect to PostgreSQL and create the database
psql -U postgres
CREATE DATABASE linkedin_publisher_db;
\q
```

### 2.6 Run Migrations

```powershell
cd backend
..\.venv\Scripts\python.exe manage.py migrate
```

### 2.7 Create Superuser (Optional)

```powershell
..\.venv\Scripts\python.exe manage.py createsuperuser
```

### 2.8 Start Django Server

```powershell
..\.venv\Scripts\python.exe manage.py runserver
```

The API will be available at `http://localhost:8000/`.

---

## Step 3: Frontend Setup

### 3.1 Install Dependencies

```powershell
cd RP_socialmedia
npm install
```

### 3.2 Start Vite Dev Server

```powershell
npm run dev
```

The frontend will be available at `http://localhost:5173/`.

---

## Step 4: Start Celery (Optional — needed for publishing)

In a **separate terminal** from the Django server:

```powershell
cd backend
..\.venv\Scripts\python.exe -m celery -A linkedin_publisher_backend worker -l info
```

---

## Step 5: Verify Everything

1. Open `http://localhost:5173/` in your browser.
2. The Social Studio dashboard should load.
3. Open `http://localhost:8000/admin/` for the Django admin.
4. Run `..\.venv\Scripts\python.exe manage.py check` to verify no system issues.

---

## Configuration Reference

### `backend/.env`

```
SECRET_KEY=django-insecure-replace-with-a-real-key
DEBUG=True
DB_NAME=linkedin_publisher_db
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
LINKEDIN_CLIENT_ID=your-linkedin-client-id
LINKEDIN_CLIENT_SECRET=your-linkedin-client-secret
LINKEDIN_REDIRECT_URI=http://localhost:8000/auth/linkedin/callback
FIELD_ENCRYPTION_KEY=your-encryption-key-here
REDIS_URL=redis://localhost:6379/0
```

### `RP_socialmedia/.env` (if needed)

Not required for basic development. Vite uses the `vite.config.js` for configuration.

---

## Quick Start (Docker — Future)

*Coming soon: Docker Compose setup for one-command startup.*
