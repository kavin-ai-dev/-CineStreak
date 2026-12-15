from django.contrib import admin
from django.utils import timezone
from .models import CinemaPost, PostReport

@admin.register(PostReport)
class PostReportAdmin(admin.ModelAdmin):
    list_display=('post_id','reporter','created_at','resolved_at')
    list_filter=('resolved_at',)
    readonly_fields=('post','reporter','reason','created_at','resolved_at')
    actions=('resolve_reports',)
    def has_add_permission(self,request): return False
    @admin.action(description='Mark selected reports reviewed',permissions=['change'])
    def resolve_reports(self,request,queryset):
        queryset.filter(resolved_at__isnull=True).update(resolved_at=timezone.now())

@admin.register(CinemaPost)
class CinemaPostAdmin(admin.ModelAdmin):
    list_display=('id','author','friends_only','spoiler','moderation_hidden','created_at')
    list_filter=('moderation_hidden','friends_only','spoiler')
    readonly_fields=('author','title','body','friends_only','spoiler','pinned','created_at','moderation_hidden')
    actions=('hide_posts','restore_posts')
    def has_add_permission(self,request): return False
    @admin.action(description='Hide selected posts from all members',permissions=['change'])
    def hide_posts(self,request,queryset): queryset.update(moderation_hidden=True)
    @admin.action(description='Restore selected posts to original visibility',permissions=['change'])
    def restore_posts(self,request,queryset): queryset.update(moderation_hidden=False)
