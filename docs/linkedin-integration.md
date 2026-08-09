# LinkedIn Integration

> **Status:** Scaffold only. The `linkedin_integration` app has been created with placeholder files. Models, views, serializers, and Celery tasks will be implemented in upcoming iterations.

## Purpose

The `linkedin_integration` Django app handles everything related to LinkedIn:
- **OAuth 2.0 authentication** — Allow users to sign in with LinkedIn and obtain access tokens.
- **Token management** — Securely store, refresh, and encrypt access tokens.
- **Content publishing** — Post text, images, and articles to LinkedIn.
- **Post management** — Track published posts and their status.

---

## App Structure

```
linkedin_integration/
├── __init__.py                # Empty
├── admin.py                   # Admin interface registration
├── apps.py                    # App configuration
├── models.py                  # Database models (to be written)
├── views.py                   # API views (to be written)
├── tests.py                   # Unit tests (to be written)
├── urls.py                    # URL patterns (to be created)
├── serializers.py             # DRF serializers (to be created)
├── tasks.py                   # Celery tasks (to be created)
└── migrations/                # Database migrations
    └── __init__.py
```

---

## Planned Models

### `LinkedInUser`

Stores LinkedIn account information linked to a Django user.

| Field | Type | Description |
|---|---|---|
| `user` | OneToOneField(Django User) | Link to Django's built-in User model |
| `linkedin_user_id` | CharField | LinkedIn's unique user ID (`sub` claim in JWT) |
| `access_token` | EncryptedTextField | LinkedIn OAuth access token (encrypted at rest) |
| `refresh_token` | EncryptedTextField (nullable) | LinkedIn refresh token (if available) |
| `token_expires_at` | DateTimeField | When the access token expires |
| `profile_picture` | URLField (nullable) | LinkedIn profile photo URL |
| `headline` | CharField (nullable) | LinkedIn headline/tagline |
| `created_at` | DateTimeField | Auto-set on creation |
| `updated_at` | DateTimeField | Auto-updated |

**Why encrypt tokens?** LinkedIn access tokens grant API access to post on behalf of a user. If the database is compromised, unencrypted tokens would allow an attacker to impersonate users. Using Fernet symmetric encryption from the `cryptography` library ensures tokens are safe at rest.

### `LinkedInPost`

Stores information about posts published to LinkedIn.

| Field | Type | Description |
|---|---|---|
| `user` | ForeignKey(User) | The user who created the post |
| `linkedin_user` | ForeignKey(LinkedInUser) | The LinkedIn account used |
| `content` | TextField | Post text/content |
| `media_urls` | JSONField (nullable) | Array of URLs for attached media |
| `posted_at` | DateTimeField (nullable) | When the post was published |
| `status` | CharField | `draft`, `queued`, `published`, `failed` |
| `linkedin_post_id` | CharField (nullable) | LinkedIn's post ID after publishing |
| `error_message` | TextField (nullable) | Error details if publishing failed |
| `celery_task_id` | CharField (nullable) | Celery task ID for tracking |
| `created_at` | DateTimeField | Auto-set |
| `updated_at` | DateTimeField | Auto-updated |

---

## Planned API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/auth/linkedin/login/` | Redirect user to LinkedIn OAuth page |
| GET | `/auth/linkedin/callback/` | OAuth callback — exchange code for token |
| POST | `/api/posts/` | Create and queue a new post for publishing |
| GET | `/api/posts/` | List user's posts |
| GET | `/api/posts/{id}/` | Get post details and status |
| DELETE | `/api/posts/{id}/` | Delete a post |
| GET | `/api/linkedin/profile/` | Get connected LinkedIn profile info |
| DELETE | `/api/linkedin/disconnect/` | Disconnect LinkedIn account |

---

## OAuth Flow

```mermaid
sequenceDiagram
    participant React as React Frontend
    participant Django as Django API
    participant LI as LinkedIn API

    React->>Django: GET /auth/linkedin/login/
    Django-->>React: 302 Redirect to LinkedIn
    React->>LI: User authorizes on LinkedIn
    LI->>React: 302 Redirect to callback?code=xxx
    React->>Django: GET /auth/linkedin/callback/?code=xxx
    Django->>LI: POST code + client_secret → access_token
    LI-->>Django: { access_token, expires_in, ... }
    Django->>Django: Encrypt & store token
    Django-->>React: 302 Redirect /?connected=true
```

**Step by step:**

1. User clicks "Connect LinkedIn" → frontend redirects to `/auth/linkedin/login/`.
2. Django redirects to LinkedIn's authorization URL with `client_id`, `redirect_uri`, and requested scopes.
3. User authorizes the app on LinkedIn's site.
4. LinkedIn redirects back to `/auth/linkedin/callback/?code=xxx`.
5. Django exchanges the `code` for an access token via POST to LinkedIn's API.
6. Django encrypts the token using `cryptography.fernet.Fernet` and stores it.
7. Django redirects the user back to the frontend with a success indicator.

---

## Encryption Strategy

**Library:** `cryptography` (specifically `fernet`)

**Why Fernet?**
- Symmetric encryption (same key encrypts and decrypts).
- Built-in timestamp checking to prevent token reuse.
- Simple API — `encrypt()` and `decrypt()` methods.
- Standard library in Python, well-audited.

**Key management:**
- The encryption key is set via `FIELD_ENCRYPTION_KEY` in `.env`.
- Generate a key: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
- **Never** hardcode the key in source code.
- **Never** commit the key to version control.

---

## Celery Tasks (Planned)

| Task | Description |
|---|---|
| `publish_to_linkedin(post_id)` | Takes a post ID, decrypts the user's token, calls LinkedIn API, updates post status |
| `refresh_linkedin_token(user_id)` | Refreshes an expiring access token |
| `check_post_status(post_id)` | Polls LinkedIn for post status updates |

---

## LinkedIn API Scopes

The app requests the following scopes during OAuth:

| Scope | Why needed |
|---|---|
| `openid` | Get user's LinkedIn profile info |
| `profile` | Read user's name, headline, profile picture |
| `email` | Read user's email address |
| `w_member_social` | Create posts on behalf of the user |

---

## Development Notes

### Registering a LinkedIn App

1. Go to https://www.linkedin.com/developers/apps
2. Click **Create app**.
3. Fill in app name, LinkedIn page, and privacy policy URL.
4. Under **Products**, request **Sign In with LinkedIn** and **Share on LinkedIn**.
5. In **Auth**, add your redirect URI: `http://localhost:8000/auth/linkedin/callback`.
6. Copy **Client ID** and **Client Secret** into `backend/.env`.

### Testing the OAuth Flow

```bash
# 1. Ensure the Django dev server is running
cd backend
..\.venv\Scripts\python.exe manage.py runserver

# 2. Open in browser:
http://localhost:8000/auth/linkedin/login/

# 3. You'll be redirected to LinkedIn for authorization.
# 4. After authorizing, you'll be redirected back to the frontend.
```

### Common Issues

- **Redirect URI mismatch:** Ensure the URI in your LinkedIn app settings exactly matches `LINKEDIN_REDIRECT_URI` in `.env`, including `http://` vs `https://` and trailing slashes.
- **Token expired:** LinkedIn access tokens expire after 60 days. The planned `refresh_linkedin_token` task is designed to handle this.
- **Scope not approved:** If you get a scope error, check that the products are enabled in your LinkedIn developer app.
