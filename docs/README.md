# RP SocialM — Multi-Platform Social Media Scheduler

**RP SocialM** is a full-stack web application that lets users create, schedule, and publish social media posts across multiple platforms from a single interface. Currently it supports **Instagram, Telegram, Facebook, X/Twitter, and LinkedIn**.

The project is a **monorepo** containing a React frontend and a Django REST Framework backend.

---

## Quick Links

| Document | What it covers |
|---|---|
| [Architecture Overview](architecture.md) | High-level system design, frontend-backend communication, request lifecycle |
| [Setup Guide](setup.md) | First-time setup, environment config, running the project locally |
| [Backend Structure](backend-structure.md) | Django project layout, settings, apps, Celery configuration |
| [Frontend Structure](frontend-structure.md) | React app structure, components, styling approach |
| [LinkedIn Integration](linkedin-integration.md) | OAuth flow, API integration, encryption, business logic |
| [API Reference](api.md) | All REST endpoints, request/response formats, auth |
| [Database](database.md) | Models, relationships, migrations, data flow |
| [Deployment](deployment.md) | Build steps, deployment process, environment considerations |
| [Common Pitfalls](pitfalls.md) | Mistakes to avoid, debugging tips, known gotchas |

---

## Project at a Glance

```
RP_socialM/
├── backend/                    # Django REST Framework API
│   ├── linkedin_publisher_backend/   # Project config (settings, urls, wsgi, celery)
│   ├── linkedin_integration/         # LinkedIn OAuth & publishing app
│   ├── .env                    # Environment variables (gitignored)
│   └── manage.py               # Django CLI entry point
├── RP_socialmedia/             # React + Vite frontend
│   ├── src/
│   │   ├── components/         # Reusable UI components
│   │   ├── App.jsx             # Root component
│   │   └── main.jsx            # Vite entry point
│   └── package.json
├── .venv/                      # Python virtual environment
├── .gitignore
└── docs/                       # You are here
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 19, Vite 8, Tailwind CSS v4 | UI rendering, dev server, styling |
| Backend | Django 6.0, Django REST Framework | API server, business logic, database |
| Database | PostgreSQL | Persistent storage |
| Async Tasks | Celery + Redis | Background job processing (publishing, OAuth token refresh) |
| Auth | LinkedIn OAuth 2.0 | User authentication via LinkedIn |
| Encryption | Python `cryptography` | Encrypting sensitive tokens at rest |
