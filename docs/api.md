# API Reference

> **Status:** The API endpoints listed below are planned but not yet implemented. The root `urls.py` currently only includes the Django admin at `/admin/`.

## Base URL

```
http://localhost:8000
```

All endpoints return JSON responses.

---

## Authentication

### Currently configured

In `settings.py`:

```python
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}
```

- **SessionAuthentication** — Used when logged into the Django admin or when the frontend sends session cookies.
- **BasicAuthentication** — Used for API testing with username/password.
- **Default permission** — All endpoints require authentication (unless explicitly overridden with `AllowAny`).

### Planned — LinkedIn OAuth

Users will authenticate via LinkedIn OAuth 2.0. See [LinkedIn Integration](linkedin-integration.md) for details.

---

## Planned Endpoints

### LinkedIn Authentication

#### `GET /auth/linkedin/login/`

Redirects the user to LinkedIn's OAuth authorization page.

**Response:** `302 Redirect` to `https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id=...`

---

#### `GET /auth/linkedin/callback/`

LinkedIn redirects back to this URL after the user authorizes the app.

**Query Parameters:**
| Parameter | Type | Required | Description |
|---|---|---|---|
| `code` | string | Yes | Authorization code from LinkedIn |
| `state` | string | No | CSRF state token (to be implemented) |

**Response:** `302 Redirect` to the frontend (e.g., `http://localhost:5173/?connected=true`)

**Errors:**
| Status | Reason |
|---|---|
| `400` | Missing or invalid `code` parameter |
| `401` | LinkedIn rejected the authorization |
| `500` | Failed to exchange code for token |

---

### Posts

#### `POST /api/posts/`

Create a new post and queue it for publishing.

**Request Body:**
```json
{
    "content": "Excited to share our new feature!",
    "media_urls": ["https://example.com/image1.jpg"],
    "linkedin_user_id": 1
}
```

**Response:** `201 Created`
```json
{
    "id": 42,
    "status": "queued",
    "created_at": "2026-07-12T16:30:00Z",
    "celery_task_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Errors:**
| Status | Reason |
|---|---|
| `400` | Missing `content` or invalid data |
| `401` | Not authenticated |
| `404` | LinkedIn user not found |

---

#### `GET /api/posts/`

List all posts for the authenticated user.

**Query Parameters:**
| Parameter | Type | Description |
|---|---|---|
| `status` | string | Filter by status: `draft`, `queued`, `published`, `failed` |
| `page` | integer | Page number (paginated, 20 per page) |

**Response:** `200 OK`
```json
{
    "count": 50,
    "next": "http://localhost:8000/api/posts/?page=2",
    "previous": null,
    "results": [
        {
            "id": 42,
            "content": "Excited to share our new feature!",
            "status": "published",
            "linkedin_post_id": "urn:li:share:12345",
            "posted_at": "2026-07-12T16:31:00Z",
            "created_at": "2026-07-12T16:30:00Z"
        }
    ]
}
```

---

#### `GET /api/posts/{id}/`

Get details of a specific post.

**Response:** `200 OK`
```json
{
    "id": 42,
    "content": "Excited to share our new feature!",
    "media_urls": ["https://example.com/image1.jpg"],
    "status": "published",
    "linkedin_post_id": "urn:li:share:12345",
    "posted_at": "2026-07-12T16:31:00Z",
    "error_message": null,
    "celery_task_id": "550e8400-e29b-41d4-a716-446655440000",
    "created_at": "2026-07-12T16:30:00Z",
    "updated_at": "2026-07-12T16:31:00Z"
}
```

**Errors:**
| Status | Reason |
|---|---|
| `404` | Post not found |

---

#### `DELETE /api/posts/{id}/`

Delete a post. If the post is currently queued, the Celery task is also revoked.

**Response:** `204 No Content`

**Errors:**
| Status | Reason |
|---|---|
| `404` | Post not found |

---

### LinkedIn Profile

#### `GET /api/linkedin/profile/`

Get the connected LinkedIn profile information.

**Response:** `200 OK`
```json
{
    "id": 1,
    "linkedin_user_id": "abc123def",
    "profile_picture": "https://media.licdn.com/...",
    "headline": "Software Engineer at Example Corp",
    "connected_since": "2026-06-01T10:00:00Z"
}
```

**Errors:**
| Status | Reason |
|---|---|
| `401` | Not authenticated |
| `404` | No LinkedIn account connected |

---

#### `DELETE /api/linkedin/disconnect/`

Disconnect the LinkedIn account. The access token is deleted.

**Response:** `204 No Content`

---

## Error Response Format

All errors follow a consistent format:

```json
{
    "detail": "Human-readable error message",
    "code": "error_code" (optional)
}
```

Validation errors (400) use DRF's standard format:

```json
{
    "content": ["This field is required."],
    "media_urls": ["Expected a list of items but got type \"str\"."]
}
```

---

## Pagination

List endpoints use Django REST Framework's `PageNumberPagination`. Default page size is 20.

**Query parameters:** `?page=2`  
**Response includes:** `count`, `next`, `previous`, `results`

---

## Status Codes Summary

| Code | Meaning |
|---|---|
| 200 | Success |
| 201 | Created (POST) |
| 202 | Accepted (async task queued) |
| 204 | No Content (DELETE) |
| 400 | Bad Request (validation error) |
| 401 | Unauthorized (not authenticated) |
| 404 | Not Found |
| 500 | Internal Server Error |
