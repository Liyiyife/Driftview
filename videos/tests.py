from django.test import Client, TestCase
from django.urls import reverse

from users.models import UserModel
from .models import VideoModel


class VideoPagesTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = UserModel.objects.create_user(username='alice', password='pass1234', phone='123456789')
        self.video = VideoModel.objects.create(
            title='Campus Tour',
            running_time='01:20',
            running_count=2,
            like_count=1,
            comment_count=0,
            is_success=True,
            user=self.user,
            video_file='videos/demo.mp4',
        )

    def test_home_page_loads(self):
        response = self.client.get(reverse('videos:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'For You')

    def test_video_detail_loads(self):
        response = self.client.get(reverse('videos:video_detail', args=[self.video.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Campus Tour')
