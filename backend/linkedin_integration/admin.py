from django.contrib import admin
from .models import LinkedInAccount, LinkedInPost, LinkedInPostMedia


class LinkedInPostInline(admin.TabularInline):
    model = LinkedInPost
    fields = ('caption', 'status', 'linkedin_post_urn', 'created_at')
    readonly_fields = ('created_at',)
    extra = 0


@admin.register(LinkedInAccount)
class LinkedInAccountAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'user', 'is_active', 'token_expires_at', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('display_name', 'linkedin_user_id', 'user__email')
    readonly_fields = ('access_token', 'refresh_token', 'created_at', 'updated_at')
    inlines = [LinkedInPostInline]


@admin.register(LinkedInPost)
class LinkedInPostAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'status', 'created_at', 'attempted_at', 'completed_at')
    list_filter = ('status',)
    search_fields = ('caption', 'linkedin_post_urn')
    readonly_fields = ('created_at',)


@admin.register(LinkedInPostMedia)
class LinkedInPostMediaAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'media_type', 'file', 'linkedin_asset_urn')
    list_filter = ('media_type',)
