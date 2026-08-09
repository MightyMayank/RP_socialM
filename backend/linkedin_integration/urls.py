from django.urls import path
from . import views

urlpatterns = [
    path('api/linkedin/oauth/initiate/', views.initiate_oauth, name='linkedin-oauth-initiate'),
    path('api/linkedin/oauth/callback/', views.oauth_callback, name='linkedin-oauth-callback'),
    path('api/linkedin/posts/', views.create_post, name='linkedin-post-create'),
    path('api/linkedin/posts/<uuid:post_id>/status/', views.post_status, name='linkedin-post-status'),
    path('api/linkedin/media/upload/', views.upload_media, name='linkedin-media-upload'),
]
