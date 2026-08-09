from rest_framework import serializers
from .models import LinkedInPost, LinkedInPostMedia


class LinkedInPostCreateSerializer(serializers.Serializer):
    caption = serializers.CharField()
    media_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        default=list,
    )

    def validate_media_ids(self, value):
        if not value:
            return []
        existing = set(LinkedInPostMedia.objects.filter(
            id__in=value
        ).values_list('id', flat=True))
        missing = [str(uid) for uid in value if uid not in existing]
        if missing:
            raise serializers.ValidationError(f'Media not found: {missing}')
        return value


class LinkedInPostStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = LinkedInPost
        fields = ['id', 'status', 'error_message', 'linkedin_post_urn', 'created_at',
                  'attempted_at', 'completed_at']
        read_only_fields = fields
