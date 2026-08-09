# Architecture Overview

## High-Level Diagram

```mermaid
graph TB
    Browser["Browser (React SPA)"]
    Vite["Vite Dev Server<br/>localhost:5173"]
    Django["Django REST API<br/>localhost:8000"]
    Postgres[("PostgreSQL Database")]
    Redis[("Redis (Celery Broker)")]
    Celery["Celery Workers"]

    Browser -->|HTTP| Vite
    Vite -->|API Requests| Django
    Django -->|ORM| Postgres
    Django -->|Tasks| Redis
    Redis --> Celery
    Celery -->|LinkedIn API| LinkedIn["LinkedIn API"]
    Celery -->|Read/Write| Postgres

    subgraph Frontend [RP_socialmedia/]
        Browser
        Vite
    end

    subgraph Backend [backend/]
        Django
        Celery
    end

    subgraph Persistence
        Postgres
        Redis
    end
```

---

## Request Lifecycle

```mermaid
sequenceDiagram
    participant User as Browser (React)
    participant Vite as Vite Dev Server
    participant Django as Django API
    participant DB as PostgreSQL
    participant Celery as Celery Worker
    participant LI as LinkedIn API

    User->>Vite: React App served (localhost:5173)
    User->>Django: POST /api/posts (create & publish)
    Django->>DB: Save post record
    Django->>DB: Save access token (encrypted)
    Django->>Redis: Enqueue publish task
    Django-->>User: 202 Accepted { task_id }
    Celery->>Redis: Pick up task
    Celery->>LI: POST https://api.linkedin.com/rest/posts
    LI-->>Celery: 201 Created
    Celery->>DB: Update post status → published
```

---

## Frontend-Backend Communication

1. The **React app** runs on `localhost:5173` (Vite dev server).
2. It makes **AJAX requests** to the Django API at `http://localhost:8000`.
3. **CORS** is configured to allow requests only from `http://localhost:5173` (see `settings.py:CORS_ALLOWED_ORIGINS`).
4. The Django API returns **JSON** responses using Django REST Framework.
5. The frontend never communicates directly with LinkedIn or the database — all requests go through the Django backend.

---

## Why This Architecture?

| Decision | Rationale |
|---|---|
| **SPA + REST API** | Separates concerns — frontend is purely UI, backend handles all business logic and data. Makes it easy to add mobile clients later. |
| **Celery + Redis** | Publishing to social platforms can take seconds. Using async tasks avoids blocking the API response. The frontend gets an immediate `202 Accepted` while the work happens in the background. |
| **PostgreSQL** | Reliable, well-supported by Django ORM, great for complex queries and relations. |
| **LinkedIn OAuth stored encrypted** | Access tokens are sensitive credentials. They are encrypted at rest using `cryptography.fernet` so that even a database leak doesn't expose tokens. |
| **Monorepo** | Single repo for both frontend and backend simplifies development — one clone, one set of docs, coordinated versioning. |

---

## Key Design Decisions

1. **Per-platform captions** — The frontend allows writing a different caption for each platform (e.g., hashtags on Instagram, shorter text on X/Twitter). This is stored as a JSON field per post.

2. **Encryption at rest** — LinkedIn access tokens are encrypted before being stored in the database. The encryption key comes from `FIELD_ENCRYPTION_KEY` in `.env`.

3. **Task-based publishing** — Instead of publishing synchronously during an HTTP request, the API creates a "Post" record and enqueues a Celery task. The task handles the actual API call to LinkedIn. This makes the system resilient to network failures.

4. **CORS locked to localhost:5173** — In development, only the Vite dev server origin is allowed. This will be updated for production.
