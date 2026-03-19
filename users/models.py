
from django.contrib.auth.models import AbstractUser
from django.db import models

from campus_video_platform.utils.base_model import BaseModel


class UserModel(AbstractUser, BaseModel):
    phone = models.CharField('Phone number', max_length=20, null=True, blank=True)
    real_name = models.CharField('Real name', max_length=20, null=True, blank=True)
    nationality = models.CharField('Nationality', max_length=30, null=True, blank=True)
    city = models.CharField('City', max_length=20, null=True, blank=True)
    user_icon = models.FileField('User avatar', max_length=200, null=True, blank=True, default='avatar.jpg')
    age = models.IntegerField('Age', null=True, blank=True)
    sex = models.CharField('Sex', max_length=10, null=True, blank=True)
    nickname = models.CharField('Nickname', max_length=20, null=True, blank=True)

    class Meta:
        db_table = 't_user'
        ordering = ['id']

    def __str__(self):
        return self.username


class UserFocusModel(BaseModel):
    cur_user = models.ForeignKey(
        'UserModel',
        related_name='following_relations',
        on_delete=models.CASCADE,
        verbose_name='Follower',
    )
    focus_user = models.ForeignKey(
        'UserModel',
        related_name='follower_relations',
        on_delete=models.CASCADE,
        verbose_name='Followed creator',
    )

    class Meta:
        db_table = 't_user_focus'
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['cur_user', 'focus_user'], name='unique_follow_relation')
        ]

class UserNotification(BaseModel):
    TYPE_CHOICES = (
        ('like', 'Like'),
        ('comment', 'Comment'),
        ('follow', 'Follow'),
    )

    recipient = models.ForeignKey(
        'UserModel',
        related_name='received_notifications',
        on_delete=models.CASCADE,
    )
    sender = models.ForeignKey(
        'UserModel',
        related_name='sent_notifications',
        on_delete=models.CASCADE,
    )
    video = models.ForeignKey(
        'videos.VideoModel',
        related_name='notifications',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    content = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = 't_user_notification'
        ordering = ['-create_time']

    def __str__(self):
        return f'{self.recipient_id}-{self.notification_type}-{self.video_id}'
    def __str__(self):
        return f'{self.cur_user.username}->{self.focus_user.username}'
