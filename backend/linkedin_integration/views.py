import logging
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseRedirect

from django.utils.decorators import method_decorator
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import LinkedInAccount, LinkedInPost, LinkedInPostMedia
from .serializers import LinkedInPostCreateSerializer, LinkedInPostStatusSerializer
from .tasks import publish_linkedin_post

logger = logging.getLogger(__name__)

FRONTEND_BASE = 'http://localhost:5173'
LINKEDIN_AUTH_URL = 'https://www.linkedin.com/oauth/v2/authorization'
LINKEDIN_TOKEN_URL = 'https://www.linkedin.com/oauth/v2/accessToken'
LINKEDIN_USERINFO_URL = 'https://api.linkedin.com/v2/userinfo'
REQUIRED_SCOPES = 'openid profile email w_member_social'


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def initiate_oauth(request):
    state = secrets.token_urlsafe(32)
    request.session['linkedin_oauth_state'] = state

    params = {
        'response_type': 'code',
        'client_id': settings.LINKEDIN_CLIENT_ID,
        'redirect_uri': settings.LINKEDIN_REDIRECT_URI,
        'state': state,
        'scope': REQUIRED_SCOPES,
    }
    auth_url = f'{LINKEDIN_AUTH_URL}?{urlencode(params)}'
    return Response({'auth_url': auth_url})


@require_GET
@login_required
def oauth_callback(request):
    code = request.GET.get('code')
    state = request.GET.get('state')
    error = request.GET.get('error')

    if error:
        logger.warning('LinkedIn returned an error: %s', error)
        return HttpResponseRedirect(f'{FRONTEND_BASE}/settings?linkedin=error&detail={error}')

    if not code:
        logger.warning('LinkedIn callback missing the "code" parameter')
        return HttpResponseRedirect(f'{FRONTEND_BASE}/settings?linkedin=error&detail=missing_code')

    saved_state = request.session.pop('linkedin_oauth_state', None)
    if not saved_state or not secrets.compare_digest(saved_state, state or ''):
        logger.warning('OAuth state mismatch: saved=%s received=%s', saved_state, state)
        return HttpResponseRedirect(f'{FRONTEND_BASE}/settings?linkedin=error&detail=state_mismatch')

    try:
        token_data = _exchange_code_for_token(code)
        access_token = token_data['access_token']
        refresh_token = token_data.get('refresh_token')
        expires_in = token_data.get('expires_in', 5184000)
        token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))

        userinfo = _fetch_userinfo(access_token)
        linkedin_sub = userinfo['sub']
        display_name = userinfo.get('name', linkedin_sub)
        picture = userinfo.get('picture')

        with transaction.atomic():
            account, created = LinkedInAccount.objects.update_or_create(
                user=request.user,
                linkedin_user_id=linkedin_sub,
                defaults={
                    'access_token': access_token,
                    'refresh_token': refresh_token,
                    'token_expires_at': token_expires_at,
                    'display_name': display_name,
                    'profile_picture_url': picture,
                    'is_active': True,
                },
            )

        action = 'created' if created else 'updated'
        logger.info('LinkedIn account %s for user %s (sub=%s)', action, request.user, linkedin_sub)
        return HttpResponseRedirect(f'{FRONTEND_BASE}/settings?linkedin=connected')

    except KeyError as e:
        logger.exception('Failed to parse LinkedIn response')
        return HttpResponseRedirect(f'{FRONTEND_BASE}/settings?linkedin=error&detail=missing_field_{e.args[0]}')
    except requests.RequestException as e:
        logger.exception('HTTP error communicating with LinkedIn')
        return HttpResponseRedirect(f'{FRONTEND_BASE}/settings?linkedin=error&detail=network_error')
    except Exception as e:
        logger.exception('Unexpected error during OAuth callback')
        return HttpResponseRedirect(f'{FRONTEND_BASE}/settings?linkedin=error&detail=internal_error')


def _exchange_code_for_token(code):
    response = requests.post(
        LINKEDIN_TOKEN_URL,
        data={
            'grant_type': 'authorization_code',
            'code': code,
            'client_id': settings.LINKEDIN_CLIENT_ID,
            'client_secret': settings.LINKEDIN_CLIENT_SECRET,
            'redirect_uri': settings.LINKEDIN_REDIRECT_URI,
        },
        headers={'Accept': 'application/json'},
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()

    if 'error' in data:
        raise ValueError(f"LinkedIn token error: {data['error']} — {data.get('error_description', '')}")

    return data


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_media(request):
    file = request.FILES.get('file')
    if not file:
        return Response({'detail': 'No file provided.'}, status=400)

    content_type = file.content_type or ''
    if content_type.startswith('video/'):
        media_type = LinkedInPostMedia.MediaType.VIDEO
    else:
        media_type = LinkedInPostMedia.MediaType.IMAGE

    media = LinkedInPostMedia.objects.create(
        file=file,
        media_type=media_type,
    )

    return Response({'media_id': str(media.id)}, status=201)


def _fetch_userinfo(access_token):
    response = requests.get(
        LINKEDIN_USERINFO_URL,
        headers={'Authorization': f'Bearer {access_token}'},
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()

    if 'sub' not in data:
        raise ValueError(f'Userinfo response missing "sub": {data}')

    return data


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_post(request):
    account = LinkedInAccount.objects.filter(user=request.user, is_active=True).first()
    if not account:
        return Response(
            {'detail': 'No active LinkedIn account connected.'},
            status=400,
        )

    serializer = LinkedInPostCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    post = LinkedInPost.objects.create(
        user=request.user,
        linkedin_account=account,
        caption=serializer.validated_data['caption'],
        status=LinkedInPost.Status.QUEUED,
    )

    media_ids = serializer.validated_data.get('media_ids', [])
    if media_ids:
        LinkedInPostMedia.objects.filter(id__in=media_ids).update(post=post)

    transaction.on_commit(lambda: publish_linkedin_post.delay(str(post.id)))

    return Response({'post_id': str(post.id)}, status=201)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def post_status(request, post_id):
    try:
        post = LinkedInPost.objects.get(id=post_id, user=request.user)
    except LinkedInPost.DoesNotExist:
        return Response({'detail': 'Post not found.'}, status=404)

    serializer = LinkedInPostStatusSerializer(post)
    return Response(serializer.data)
