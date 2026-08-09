import logging
import uuid
from datetime import datetime, timedelta, timezone

import requests
from django.conf import settings
from django.db import models
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

LINKEDIN_TOKEN_URL = 'https://www.linkedin.com/oauth/v2/accessToken'


class EncryptedTextField(models.TextField):
    def __init__(self, *args, **kwargs):
        self.fernet = Fernet(settings.FIELD_ENCRYPTION_KEY.encode())
        super().__init__(*args, **kwargs)

    def get_prep_value(self, value):
        if value is not None and value != '':
            value = self.fernet.encrypt(value.encode()).decode()
        return super().get_prep_value(value)

    def from_db_value(self, value, expression, connection):
        if value is not None and value != '':
            return self.fernet.decrypt(value.encode()).decode()
        return value


class LinkedInAccount(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='linkedin_accounts',
    )
    linkedin_user_id = models.CharField(max_length=255)
    access_token = EncryptedTextField()
    refresh_token = EncryptedTextField(null=True, blank=True)
    token_expires_at = models.DateTimeField()
    display_name = models.CharField(max_length=255)
    profile_picture_url = models.URLField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'linkedin_user_id')
        verbose_name = 'LinkedIn Account'
        verbose_name_plural = 'LinkedIn Accounts'

    def refresh_if_needed(self):
        if self.token_expires_at > datetime.now(timezone.utc) + timedelta(minutes=5):
            return False

        if not self.refresh_token:
            logger.warning('Cannot refresh token for %s — no refresh_token stored', self)
            return False

        logger.info('Refreshing token for %s (expires at %s)', self, self.token_expires_at)
        response = requests.post(
            LINKEDIN_TOKEN_URL,
            data={
                'grant_type': 'refresh_token',
                'refresh_token': self.refresh_token,
                'client_id': settings.LINKEDIN_CLIENT_ID,
                'client_secret': settings.LINKEDIN_CLIENT_SECRET,
            },
            headers={'Accept': 'application/json'},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()

        if 'error' in data:
            raise ValueError(f"LinkedIn refresh error: {data['error']} — {data.get('error_description', '')}")

        self.access_token = data['access_token']
        if data.get('refresh_token'):
            self.refresh_token = data['refresh_token']
        expires_in = data.get('expires_in', 5184000)
        self.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))
        self.save(update_fields=['access_token', 'refresh_token', 'token_expires_at', 'updated_at'])

        logger.info('Token refreshed for %s — new expiry at %s', self, self.token_expires_at)
        return True

    def __str__(self):
        return f'{self.display_name} ({self.linkedin_user_id})'


class LinkedInPost(models.Model):
    class Status(models.TextChoices):
        QUEUED = 'queued', 'Queued'
        PUBLISHING = 'publishing', 'Publishing'
        SUCCESS = 'success', 'Success'
        FAILED = 'failed', 'Failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='linkedin_posts',
    )
    linkedin_account = models.ForeignKey(
        LinkedInAccount,
        on_delete=models.PROTECT,
        related_name='posts',
    )
    caption = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status,
        default=Status.QUEUED,
    )
    linkedin_post_urn = models.CharField(max_length=255, null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    attempted_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'LinkedIn Post'
        verbose_name_plural = 'LinkedIn Posts'

    def __str__(self):
        return f'Post {self.id} — {self.status}'


class LinkedInPostMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = 'image', 'Image'
        VIDEO = 'video', 'Video'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(
        LinkedInPost,
        on_delete=models.CASCADE,
        related_name='media',
        null=True,
        blank=True,
    )
    file = models.FileField(upload_to='linkedin_media/%Y/%m/')
    media_type = models.CharField(max_length=10, choices=MediaType)
    linkedin_asset_urn = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        verbose_name = 'LinkedIn Post Media'
        verbose_name_plural = 'LinkedIn Post Media'

    def __str__(self):
        return f'{self.media_type} — {self.file.name}'
