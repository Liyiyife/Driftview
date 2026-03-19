import os

from django.db import models

from campus_video_platform.utils.base_model import BaseModel


class VideoModel(BaseModel):
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg'}
    VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.webm', '.m4v', '.mpeg', '.mpg'}

    title = models.CharField('Video title', max_length=64)
    running_time = models.CharField('Duration', max_length=10, blank=True, null=True)
    video_file = models.FileField('Video file', max_length=100, upload_to='videos/')
    video_icon = models.CharField('Cover image path', max_length=100, blank=True, null=True)
    running_count = models.IntegerField('Play count', default=0)
    like_count = models.IntegerField('Like count', default=0)
    comment_count = models.IntegerField('Comment count', default=0)
    is_success = models.BooleanField('Published successfully', default=False)
    remark = models.CharField('Description', max_length=1024, blank=True, null=True)
    user = models.ForeignKey('users.UserModel', related_name='video_list', on_delete=models.CASCADE, verbose_name='Owner')

    @property
    def file_extension(self):
        file_name = getattr(self.video_file, 'name', '') or ''
        return os.path.splitext(file_name)[1].lower()

    @property
    def is_image(self):
        return self.file_extension in self.IMAGE_EXTENSIONS

    @property
    def is_video(self):
        return self.file_extension in self.VIDEO_EXTENSIONS

    @property
    def media_type(self):
        return 'image' if self.is_image else 'video'

    @property
    def media_label(self):
        return 'Image' if self.is_image else 'Video'

    class Meta:
        db_table = 't_videos'
        ordering = ['-create_time']

    def __str__(self):
        return self.title


class GalleryImage(BaseModel):
    post = models.ForeignKey('VideoModel', related_name='gallery_images', on_delete=models.CASCADE)
    image_file = models.FileField('Gallery image', max_length=100, upload_to='videos/')
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 't_gallery_images'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f'{self.post_id}-{self.sort_order}'


class VideoLike(BaseModel):
    user = models.ForeignKey('users.UserModel', related_name='video_likes', on_delete=models.CASCADE)
    video = models.ForeignKey('VideoModel', related_name='likes', on_delete=models.CASCADE)

    class Meta:
        db_table = 't_likes'
        constraints = [
            models.UniqueConstraint(fields=['user', 'video'], name='unique_video_like')
        ]
        ordering = ['-create_time']

    def __str__(self):
        return f'{self.user_id}-{self.video_id}'


class VideoComment(BaseModel):
    user = models.ForeignKey('users.UserModel', related_name='video_comments', on_delete=models.CASCADE)
    video = models.ForeignKey('VideoModel', related_name='comments', on_delete=models.CASCADE)
    content = models.TextField('Comment content')

    class Meta:
        db_table = 't_comments'
        ordering = ['-create_time']

    def __str__(self):
        return f'{self.user_id}-{self.video_id}'


class UserVideoInteraction(BaseModel):
    INTERACTION_PLAY = 1
    INTERACTION_LIKE = 2
    INTERACTION_COMMENT = 3

    INTERACTION_CHOICES = (
        (INTERACTION_PLAY, 'play'),
        (INTERACTION_LIKE, 'like'),
        (INTERACTION_COMMENT, 'comment'),
    )

    user = models.ForeignKey('users.UserModel', related_name='video_interactions', on_delete=models.CASCADE)
    video = models.ForeignKey('VideoModel', related_name='interactions', on_delete=models.CASCADE)
    interaction_type = models.PositiveSmallIntegerField('Interaction type', choices=INTERACTION_CHOICES)
    weight = models.FloatField('Weight', default=1.0)

    class Meta:
        db_table = 't_user_video_interaction'
        ordering = ['-create_time']

    def __str__(self):
        return f'{self.user_id}-{self.video_id}-{self.interaction_type}'


class OperatorLogModel(models.Model):
    ip_addr = models.CharField('IP address', max_length=65)
    method = models.CharField('Request method', max_length=10)
    user_name = models.CharField('User', max_length=65)
    operate_time = models.DateTimeField('Operate time', auto_now_add=True)
    path = models.CharField('Path', max_length=128)
    duration = models.IntegerField('Duration(ms)', default=0)
    response_type = models.CharField('Response type', max_length=65)
    status = models.IntegerField('Status code', default=200)
    is_success = models.BooleanField('Success', default=False)

    class Meta:
        db_table = 't_operator_log'
