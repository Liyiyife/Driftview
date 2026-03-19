
from django.contrib import admin

from .models import UserFocusModel, UserModel


@admin.register(UserModel)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'nickname', 'email', 'phone', 'city', 'create_time')
    search_fields = ('username', 'email', 'phone')


@admin.register(UserFocusModel)
class UserFocusAdmin(admin.ModelAdmin):
    list_display = ('id', 'cur_user', 'focus_user', 'create_time')
    search_fields = ('cur_user__username', 'focus_user__username')
