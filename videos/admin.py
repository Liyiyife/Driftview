from django.contrib import admin

from .models import GalleryImage, OperatorLogModel, VideoComment, VideoLike, VideoModel


@admin.register(VideoModel)
class VideoAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'running_count', 'like_count', 'comment_count', 'is_success', 'create_time')
    list_filter = ('is_success', 'create_time')
    search_fields = ('title', 'user__username')


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'sort_order', 'create_time')
    search_fields = ('post__title',)


@admin.register(VideoLike)
class VideoLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'video', 'create_time')


@admin.register(VideoComment)
class VideoCommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'video', 'create_time')
    search_fields = ('content', 'user__username', 'video__title')


@admin.register(OperatorLogModel)
class OperatorLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_name', 'method', 'path', 'status', 'is_success', 'operate_time')
    search_fields = ('user_name', 'path')
