import logging
from datetime import datetime, timezone

import requests
from celery import shared_task
from django.db import transaction

from .models import LinkedInPost, LinkedInPostMedia

logger = logging.getLogger(__name__)

LINKEDIN_API_BASE = 'https://api.linkedin.com'
LINKEDIN_IMAGES_INIT_URL = f'{LINKEDIN_API_BASE}/rest/images?action=initializeUpload'
LINKEDIN_POSTS_URL = f'{LINKEDIN_API_BASE}/rest/posts'
API_VERSION = '202507'
LI_HEADERS = {
    'LinkedIn-Version': API_VERSION,
    'X-Restli-Protocol-Version': '2.0.0',
}


def _auth_headers(access_token):
    return {**LI_HEADERS, 'Authorization': f'Bearer {access_token}'}


class LinkedInApiError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


def _request(method, url, **kwargs):
    kwargs.setdefault('timeout', 30)
    response = requests.request(method, url, **kwargs)
    if response.status_code in (401, 403):
        raise LinkedInApiError(
            f'LinkedIn auth error ({response.status_code}): {response.text}',
            status_code=response.status_code,
        )
    if response.status_code in (426, 429) or 500 <= response.status_code < 600:
        raise LinkedInApiError(
            f'LinkedIn transient error ({response.status_code}): {response.text}',
            status_code=response.status_code,
        )
    response.raise_for_status()
    return response


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def publish_linkedin_post(self, post_id):
    try:
        post = LinkedInPost.objects.select_related(
            'linkedin_account__user'
        ).prefetch_related('media').get(id=post_id)
    except LinkedInPost.DoesNotExist:
        logger.error('Post %s not found — cannot publish', post_id)
        return

    account = post.linkedin_account

    if not account.is_active:
        post.status = LinkedInPost.Status.FAILED
        post.error_message = 'LinkedIn account is deactivated'
        post.save(update_fields=['status', 'error_message'])
        logger.warning('Post %s failed — account is inactive', post_id)
        return

    try:
        account.refresh_if_needed()
    except Exception as e:
        post.status = LinkedInPost.Status.FAILED
        post.error_message = f'Token refresh failed: {e}'
        post.save(update_fields=['status', 'error_message'])
        logger.exception('Token refresh failed for post %s', post_id)
        return

    post.status = LinkedInPost.Status.PUBLISHING
    post.attempted_at = datetime.now(timezone.utc)
    post.save(update_fields=['status', 'attempted_at'])

    try:
        _upload_media(post, account)
        post_urn = _create_post(post, account)
    except LinkedInApiError as e:
        if e.status_code in (401, 403):
            post.status = LinkedInPost.Status.FAILED
            post.error_message = str(e)
            post.save(update_fields=['status', 'error_message', 'completed_at'])
            logger.error('Post %s failed with auth error — not retrying', post_id)
            return
        post.status = LinkedInPost.Status.FAILED
        post.error_message = str(e)
        post.save(update_fields=['status', 'error_message', 'completed_at'])
        logger.exception('Publishing failed for post %s, retrying', post_id)
        raise self.retry(exc=e)
    except Exception as e:
        post.status = LinkedInPost.Status.FAILED
        post.error_message = str(e)
        post.save(update_fields=['status', 'error_message', 'completed_at'])
        logger.exception('Publishing failed for post %s, retrying', post_id)
        raise self.retry(exc=e)

    post.status = LinkedInPost.Status.SUCCESS
    post.linkedin_post_urn = post_urn
    post.completed_at = datetime.now(timezone.utc)
    post.save(update_fields=['status', 'linkedin_post_urn', 'completed_at'])
    logger.info('Post %s published successfully — %s', post_id, post_urn)


def _upload_media(post, account):
    access_token = account.access_token
    media_items = list(post.media.all())
    if not media_items:
        return

    person_urn = f'urn:li:person:{account.linkedin_user_id}'

    for media in media_items:
        logger.info('Initializing image upload for post %s media %s', post.id, media.id)
        init_resp = _request(
            'POST',
            LINKEDIN_IMAGES_INIT_URL,
            headers={'Content-Type': 'application/json', **_auth_headers(access_token)},
            json={'initializeUploadRequest': {'owner': person_urn}},
        )
        init_data = init_resp.json().get('value', {})
        upload_url = init_data.get('uploadUrl')
        asset_urn = init_data.get('image')

        if not upload_url or not asset_urn:
            raise LinkedInApiError(
                f'Image init response missing uploadUrl or image: {init_data}'
            )

        with media.file.open('rb') as f:
            logger.info('Uploading binary for media %s to %s', media.id, upload_url)
            _request(
                'PUT',
                upload_url,
                headers={
                    **_auth_headers(access_token),
                    'Content-Type': 'application/octet-stream',
                },
                data=f,
            )

        media.linkedin_asset_urn = asset_urn
        media.save(update_fields=['linkedin_asset_urn'])
        logger.info('Media %s uploaded — asset URN: %s', media.id, asset_urn)


def _create_post(post, account):
    access_token = account.access_token
    person_urn = f'urn:li:person:{account.linkedin_user_id}'

    payload = {
        'author': person_urn,
        'commentary': post.caption,
        'visibility': 'PUBLIC',
        'distribution': {
            'feedDistribution': 'MAIN_FEED',
            'targetEntities': [],
            'thirdPartyDistributionChannels': [],
        },
        'lifecycleState': 'PUBLISHED',
        'isReshareDisabledByAuthor': False,
    }

    media_urns = [
        m.linkedin_asset_urn
        for m in post.media.all()
        if m.linkedin_asset_urn
    ]
    if media_urns:
        payload['content'] = {
            'media': {
                'id': media_urns[0],
                'title': '',
            }
        }

    logger.info('Creating LinkedIn post for %s', post.id)
    resp = _request(
        'POST',
        LINKEDIN_POSTS_URL,
        headers={'Content-Type': 'application/json', **_auth_headers(access_token)},
        json=payload,
    )

    post_urn = resp.headers.get('x-restli-id')
    if not post_urn:
        raise LinkedInApiError(
            f'Post response missing x-restli-id header: {resp.status_code} {resp.text}'
        )

    return post_urn
