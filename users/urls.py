from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = 'users'

urlpatterns = [
    path('login/', TemplateView.as_view(template_name='login.html'), name='login'),
    path('register/', TemplateView.as_view(template_name='register.html'), name='register'),
    path('check-username/', views.check_username, name='check_username'),
    path('generate-code/', views.generate_code, name='generate_code'),
    path('verify-code/', views.verify_code, name='verify_code'),
    path('submit-register/', views.submit_register, name='submit_register'),
    path('submit-login/', views.submit_login, name='submit_login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.UserInfoView.as_view(), name='user_info'),
    path('creators/', views.UserListView.as_view(), name='user_list'),
    path('follow/', views.add_focus, name='follow_user'),
    path('unfollow/', views.remove_focus, name='unfollow_user'),
    path('following/', views.my_focus, name='following_list'),
    path('notifications/', views.notification_list, name='notification_list'),
    path('creator/<int:user_id>/', views.user_profile, name='user_profile')
]
