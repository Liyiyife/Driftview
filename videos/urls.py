from django.urls import path

from . import views

app_name = 'videos'

urlpatterns = [
    path('', views.home, name='home'),
    path('home/', views.home, name='home'),
    path('index/', views.index, name='index'),
    path('upload/', views.UploadVideoView.as_view(), name='upload_video'),
    path('my-videos/', views.VideoListView.as_view(), {'mode': 'mine'}, name='my_videos'),
    path('user-videos/', views.VideoListView.as_view(), {'mode': 'user'}, name='user_videos'),
    path('<int:video_id>/', views.video_detail, name='video_detail'),
    path('play/', views.play_video, name='play_video'),
    path('<int:video_id>/delete/', views.delete_video, name='delete_video'),
    path('<int:video_id>/like/', views.toggle_like, name='toggle_like'),
    path('<int:video_id>/comments/', views.add_comment, name='add_comment'),
    path('search/', views.search_results, name='search_results')
]
