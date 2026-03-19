import os
import shutil
import subprocess

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Case, F, FloatField, IntegerField, Max, Q, Sum, Value, When
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models.functions import Coalesce
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from users.models import UserFocusModel, UserModel, UserNotification
from .models import GalleryImage, UserVideoInteraction, VideoComment, VideoLike, VideoModel


ALLOWED_IMAGE_TYPES = {
    'image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/bmp', 'image/svg+xml'
}
ALLOWED_VIDEO_TYPES = {
    'video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/x-matroska',
    'video/webm', 'video/mpeg', 'video/ogg'
}
ALLOWED_EXTENSIONS = VideoModel.IMAGE_EXTENSIONS | VideoModel.VIDEO_EXTENSIONS


def is_supported_media(uploaded_file):
    if not uploaded_file:
        return False

    content_type = (getattr(uploaded_file, 'content_type', '') or '').lower()
    ext = os.path.splitext(uploaded_file.name or '')[1].lower()

    if content_type in ALLOWED_IMAGE_TYPES or content_type in ALLOWED_VIDEO_TYPES:
        return True
    return ext in ALLOWED_EXTENSIONS


def is_image_file(file_name):
    return os.path.splitext(file_name or '')[1].lower() in VideoModel.IMAGE_EXTENSIONS


def is_video_file(file_name):
    return os.path.splitext(file_name or '')[1].lower() in VideoModel.VIDEO_EXTENSIONS


def build_gallery_items(video):
    if not video.is_image:
        return []

    items = []
    if getattr(video, 'video_file', None):
        try:
            items.append({
                'id': f'primary-{video.id}',
                'url': video.video_file.url,
                'label': f'{video.title} 1',
            })
        except ValueError:
            pass

    gallery_qs = getattr(video, 'gallery_images', None)
    if gallery_qs is not None:
        for index, image in enumerate(gallery_qs.all(), start=2):
            try:
                items.append({
                    'id': image.id,
                    'url': image.image_file.url,
                    'label': f'{video.title} {index}',
                })
            except ValueError:
                continue

    return items


def record_video_interaction(user, video, interaction_type, weight):
    if not getattr(user, 'is_authenticated', False):
        return

    UserVideoInteraction.objects.create(
        user=user,
        video=video,
        interaction_type=interaction_type,
        weight=weight,
    )


def get_popular_videos_queryset(exclude_ids=None, exclude_user_id=None):
    queryset = VideoModel.objects.filter(is_success=True).select_related('user')

    if exclude_ids:
        queryset = queryset.exclude(id__in=exclude_ids)
    if exclude_user_id:
        queryset = queryset.exclude(user_id=exclude_user_id)

    return queryset.order_by('-like_count', '-running_count', '-create_time')


def get_recommended_videos_queryset(keyword=''):
    queryset = VideoModel.objects.filter(is_success=True).select_related('user')

    if keyword:
        queryset = queryset.filter(title__icontains=keyword)

    return queryset.annotate(
        engagement_score=Coalesce(Sum('interactions__weight'), Value(0.0), output_field=FloatField())
    ).order_by('-engagement_score', '-like_count', '-running_count', '-create_time')


def build_recommendations(current_video):
    more_from_creator = VideoModel.objects.filter(
        user=current_video.user,
        is_success=True,
    ).exclude(id=current_video.id).select_related('user').order_by('-create_time')[:10]

    related_limit = 16
    related_user_ids = list(
        UserVideoInteraction.objects.filter(video=current_video)
        .values_list('user_id', flat=True)
        .distinct()
    )

    related_items = []

    if related_user_ids:
        related_candidates = list(
            UserVideoInteraction.objects.filter(
                user_id__in=related_user_ids,
                video__is_success=True,
            )
            .exclude(video_id=current_video.id)
            .exclude(video__user_id=current_video.user_id)
            .values('video_id')
            .annotate(recommendation_score=Sum('weight'), latest_interaction=Max('create_time'))
            .order_by('-recommendation_score', '-latest_interaction')[:related_limit]
        )
        ordered_ids = [item['video_id'] for item in related_candidates]

        if ordered_ids:
            preserved_order = Case(
                *[When(id=video_id, then=position) for position, video_id in enumerate(ordered_ids)],
                default=Value(len(ordered_ids)),
                output_field=IntegerField(),
            )
            related_items = list(
                VideoModel.objects.filter(id__in=ordered_ids)
                .select_related('user')
                .order_by(preserved_order)
            )

    if len(related_items) < related_limit:
        existing_ids = [current_video.id] + [item.id for item in related_items]
        fallback_items = list(
            get_popular_videos_queryset(exclude_ids=existing_ids, exclude_user_id=current_video.user_id)[:related_limit - len(related_items)]
        )
        related_items.extend(fallback_items)

    return more_from_creator, related_items


@login_required(login_url='/users/login/')
def index(request):
    return home(request)


def home(request):
    keyword = request.GET.get('keyword', '').strip()
    tab = request.GET.get('tab', 'for-you')
    page_num = request.GET.get('page', 1)

    queryset = get_recommended_videos_queryset(keyword=keyword)

    if tab == 'following':
        if request.user.is_authenticated:
            following_ids = UserFocusModel.objects.filter(cur_user=request.user).values_list('focus_user_id', flat=True)
            queryset = queryset.filter(user_id__in=following_ids)
        else:
            queryset = queryset.none()

    banner_videos = list(queryset[:5])
    banner_ids = [video.id for video in banner_videos]

    paged_queryset = queryset.exclude(id__in=banner_ids)

    paginator = Paginator(paged_queryset, 10)
    try:
        video_page = paginator.page(page_num)
    except PageNotAnInteger:
        video_page = paginator.page(1)
    except EmptyPage:
        video_page = paginator.page(paginator.num_pages if paginator.count else 1)

    page_videos = list(video_page.object_list)
    show_banner = video_page.number == 1

    if show_banner:
        top_videos = page_videos[:6]
        bottom_videos = page_videos[6:10]
    else:
        top_videos = []
        bottom_videos = []

    return render(request, 'home.html', {
        'banner_videos': banner_videos if show_banner else [],
        'top_videos': top_videos,
        'bottom_videos': bottom_videos,
        'page_videos': page_videos,
        'show_banner': show_banner,
        'video_page': video_page,
        'page_range': paginator.page_range,
        'current_page': video_page.number,
        'active_tab': tab,
        'keyword': keyword,
        'show_sidebar': False,
    })


def get_media_tool_paths():
    ffmpeg_path = getattr(settings, 'FFMPEG_PATH', '') or shutil.which('ffmpeg')
    ffprobe_path = getattr(settings, 'FFPROBE_PATH', '') or shutil.which('ffprobe')
    return ffmpeg_path, ffprobe_path


def run_media_commands(video_path, image_path):
    ffmpeg_path, ffprobe_path = get_media_tool_paths()
    if not ffmpeg_path or not ffprobe_path:
        return False, 0

    duration_cmd = [
        ffprobe_path, '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1', '-i', video_path,
    ]
    cover_cmd = [ffmpeg_path, '-ss', '00:00:05', '-i', video_path, '-vframes', '1', image_path, '-y']

    try:
        duration_result = subprocess.run(duration_cmd, capture_output=True, text=True)
        cover_result = subprocess.run(cover_cmd, capture_output=True, text=True)
    except FileNotFoundError:
        return False, 0

    if duration_result.returncode != 0 or cover_result.returncode != 0:
        return False, 0

    try:
        seconds = int(float(duration_result.stdout.strip()))
    except (TypeError, ValueError):
        seconds = 0

    return True, seconds


def process_video_assets(video_id, video_path, image_path):
    ok, seconds = run_media_commands(video_path, image_path)

    if ok:
        image_name = os.path.basename(image_path)
        running_time = '%02d:%02d' % (int(seconds / 60), seconds % 60)
        VideoModel.objects.filter(id=video_id).update(
            video_icon=image_name,
            running_time=running_time,
            is_success=True,
        )
    else:
        VideoModel.objects.filter(id=video_id).update(
            running_time='00:00',
            is_success=True,
        )


def process_uploaded_media(video):
    media_dir = os.path.join(settings.BASE_DIR, 'media')
    os.makedirs(media_dir, exist_ok=True)

    file_name = getattr(video.video_file, 'name', '')
    if is_image_file(file_name):
        VideoModel.objects.filter(id=video.id).update(
            video_icon=file_name,
            running_time='IMAGE',
            is_success=True,
        )
        return

    image_path = os.path.join(media_dir, f'{video.id}.jpg')
    process_video_assets(video.id, video.video_file.path, image_path)


class UploadVideoView(LoginRequiredMixin, View):
    login_url = reverse_lazy('users:login')

    def get(self, request):
        return render(request, 'upload.html', {
            'show_sidebar': True,
            'use_toast_messages': True,
        })

    def post(self, request):
        title = request.POST.get('title', '').strip()
        remark = request.POST.get('remark', '').strip()
        media_files = [media for media in request.FILES.getlist('video') if getattr(media, 'name', '')]

        if not title:
            messages.error(request, 'Title is required.')
            return redirect('videos:upload_video')
        if not media_files:
            messages.error(request, 'Please choose an image or video file.')
            return redirect('videos:upload_video')
        if any(not is_supported_media(media) for media in media_files):
            messages.error(request, 'Only common image and video files are supported.')
            return redirect('videos:upload_video')

        contains_video = any(is_video_file(media.name) for media in media_files)
        contains_image = any(is_image_file(media.name) for media in media_files)

        if contains_video and len(media_files) > 1:
            messages.error(request, 'A post can contain only one video. Please upload the video by itself.')
            return redirect('videos:upload_video')
        if contains_video and contains_image:
            messages.error(request, 'Please upload either one video or one or more images in the same post.')
            return redirect('videos:upload_video')

        primary_file = media_files[0]
        video = VideoModel.objects.create(
            title=title,
            remark=remark,
            video_file=primary_file,
            user=request.user,
        )

        if contains_image:
            for order, image_file in enumerate(media_files[1:], start=1):
                GalleryImage.objects.create(post=video, image_file=image_file, sort_order=order)

        process_uploaded_media(video)
        messages.success(request, f'Uploaded "{video.title}" successfully.')
        return redirect('videos:my_videos')


class VideoListView(LoginRequiredMixin, View):
    login_url = reverse_lazy('users:login')

    def get(self, request, mode):
        if mode == 'mine':
            return self.my_video_list(request)
        if mode == 'user':
            return self.user_video_list(request)
        return HttpResponseBadRequest('Unsupported mode.')

    def my_video_list(self, request):
        videos = VideoModel.objects.filter(user=request.user, is_success=True).select_related('user').order_by('-create_time')
        page_num = request.GET.get('page', 1)
        paginator = Paginator(videos, 4)

        try:
            page = paginator.page(page_num)
        except PageNotAnInteger:
            page = paginator.page(1)
        except EmptyPage:
            page = paginator.page(paginator.num_pages if paginator.count else 1)

        return render(request, 'my_video_list.html', {
            'video_page': page,
            'page_range': paginator.page_range,
            'current_page': page.number,
            'show_sidebar': True,
            'use_toast_messages': True,
        })

    def user_video_list(self, request):
        user_id = request.GET.get('uid')
        profile_user = get_object_or_404(UserModel, id=user_id)
        videos = VideoModel.objects.filter(user=profile_user, is_success=True).select_related('user').order_by('-create_time')
        return render(request, 'user_video_list.html', {
            'video_list': videos,
            'my_user': profile_user,
            'show_sidebar': True,
        })


@ensure_csrf_cookie
def video_detail(request, video_id):
    video = get_object_or_404(
        VideoModel.objects.select_related('user').prefetch_related('gallery_images'),
        id=video_id,
        is_success=True,
    )

    # Count a view whenever the detail page is actually opened.
    VideoModel.objects.filter(id=video.id).update(running_count=F('running_count') + 1)
    video.refresh_from_db(fields=['running_count'])

    if request.user.is_authenticated:
        record_video_interaction(
            request.user,
            video,
            UserVideoInteraction.INTERACTION_PLAY,
            1.0,
        )

    comments = VideoComment.objects.filter(video=video).select_related('user')
    is_liked = False
    is_following = False
    more_from_creator, related_items = build_recommendations(video)
    gallery_items = build_gallery_items(video)

    if request.user.is_authenticated:
        is_liked = VideoLike.objects.filter(user=request.user, video=video).exists()
        if request.user != video.user:
            is_following = UserFocusModel.objects.filter(cur_user=request.user, focus_user=video.user).exists()

    return render(request, 'video_detail.html', {
        'video': video,
        'comments': comments,
        'is_liked': is_liked,
        'is_following': is_following,
        'more_from_creator': more_from_creator,
        'related_items': related_items,
        'gallery_items': gallery_items,
        'keyword': '',
        'show_sidebar': False,
    })


@require_POST
def play_video(request):
    video_id = request.POST.get('video_id')
    video = get_object_or_404(VideoModel, id=video_id, is_success=True)

    VideoModel.objects.filter(id=video.id).update(running_count=F('running_count') + 1)

    if request.user.is_authenticated:
        record_video_interaction(
            request.user,
            video,
            UserVideoInteraction.INTERACTION_PLAY,
            1.0,
        )

    video.refresh_from_db(fields=['running_count'])
    return JsonResponse({'ok': True, 'running_count': video.running_count})


@require_POST
@login_required(login_url='/users/login/')
def delete_video(request, video_id):
    video = get_object_or_404(VideoModel.objects.prefetch_related('gallery_images'), id=video_id, user=request.user)

    file_paths = set()
    if video.video_file and getattr(video.video_file, 'path', ''):
        file_paths.add(video.video_file.path)

    if video.video_icon:
        if os.path.isabs(video.video_icon):
            file_paths.add(video.video_icon)
        else:
            file_paths.add(os.path.join(settings.MEDIA_ROOT, video.video_icon))

    for gallery_image in video.gallery_images.all():
        if gallery_image.image_file and getattr(gallery_image.image_file, 'path', ''):
            file_paths.add(gallery_image.image_file.path)

    video_title = video.title
    video.delete()

    for file_path in file_paths:
        try:
            if file_path and os.path.isfile(file_path):
                os.remove(file_path)
        except OSError:
            pass

    messages.success(request, f'Deleted "{video_title}" successfully.')
    return redirect('videos:my_videos')


@require_POST
@login_required(login_url='/users/login/')
def toggle_like(request, video_id):
    video = get_object_or_404(VideoModel, id=video_id, is_success=True)
    like, created = VideoLike.objects.get_or_create(user=request.user, video=video)

    if created:
        VideoModel.objects.filter(id=video.id).update(like_count=F('like_count') + 1)
        record_video_interaction(
            request.user,
            video,
            UserVideoInteraction.INTERACTION_LIKE,
            5.0,
        )
        liked = True
        if request.user != video.user:
            UserNotification.objects.create(
                recipient=video.user,
                sender=request.user,
                video=video,
                notification_type='like',
                content=f'{request.user.nickname or request.user.username} liked your video.',
            )
    else:
        like.delete()
        VideoModel.objects.filter(id=video.id, like_count__gt=0).update(like_count=F('like_count') - 1)
        liked = False

    video.refresh_from_db(fields=['like_count'])
    return JsonResponse({'liked': liked, 'like_count': video.like_count})


@require_POST
@login_required(login_url='/users/login/')
def add_comment(request, video_id):
    video = get_object_or_404(VideoModel, id=video_id, is_success=True)
    content = request.POST.get('content', '').strip()

    if not content:
        return redirect('videos:video_detail', video_id=video.id)

    if request.user != video.user:
        UserNotification.objects.create(
            recipient=video.user,
            sender=request.user,
            video=video,
            notification_type='comment',
            content=f'{request.user.nickname or request.user.username} commented on your video.',
        )

    VideoComment.objects.create(user=request.user, video=video, content=content)
    record_video_interaction(
        request.user,
        video,
        UserVideoInteraction.INTERACTION_COMMENT,
        8.0,
    )
    VideoModel.objects.filter(id=video.id).update(comment_count=F('comment_count') + 1)
    detail_url = reverse('videos:video_detail', kwargs={'video_id': video.id})
    return redirect(f'{detail_url}#comments')


def search_results(request):
    keyword = request.GET.get('keyword', '').strip()
    page_num = request.GET.get('page', 1)

    queryset = VideoModel.objects.filter(is_success=True).select_related('user').order_by('-create_time')

    if keyword:
        queryset = queryset.filter(
            Q(title__icontains=keyword) |
            Q(user__username__iexact=keyword) |
            Q(user__nickname__iexact=keyword)
        )

    paginator = Paginator(queryset, 12)
    try:
        video_page = paginator.page(page_num)
    except PageNotAnInteger:
        video_page = paginator.page(1)
    except EmptyPage:
        video_page = paginator.page(paginator.num_pages if paginator.count else 1)

    return render(request, 'search_results.html', {
        'keyword': keyword,
        'video_page': video_page,
        'video_list': video_page.object_list,
        'result_count': paginator.count,
        'page_range': paginator.page_range,
        'current_page': video_page.number,
        'show_sidebar': False,
    })
