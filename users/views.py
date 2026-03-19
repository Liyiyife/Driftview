
import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from django.contrib import auth
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.decorators.http import require_GET, require_POST
from django.urls import reverse
from django.core.files.base import ContentFile
import os
import time

from .models import UserFocusModel, UserModel, UserNotification

@require_POST
def check_username(request):
    username = request.POST.get('username', '').strip()
    exists = UserModel.objects.filter(username=username).exists()
    return JsonResponse({'valid': not exists})


@require_GET
def generate_code(request):
    bg_color = (random.randrange(20, 100), random.randrange(20, 100), random.randrange(100, 255))
    width, height = 120, 38
    image = Image.new('RGB', (width, height), bg_color)
    draw = ImageDraw.Draw(image)

    for _ in range(100):
        x = random.randrange(0, width)
        y = random.randrange(0, height)
        fill = (random.randrange(0, 255), random.randrange(0, 255), random.randrange(0, 255))
        draw.point((x, y), fill=fill)

    chars = 'ABCDEFGHIJKLMNOPQRSTUVXYZ0123456789'
    code = ''.join(random.choice(chars) for _ in range(4))
    try:
        font = ImageFont.truetype('arial.ttf', 23)
    except OSError:
        font = ImageFont.load_default()

    for index, ch in enumerate(code):
        draw.text((5 + index * 25, 6), ch, font=font, fill=(random.randrange(0, 255), random.randrange(0, 255), random.randrange(0, 255)))

    request.session['verify_code'] = code
    buf = BytesIO()
    image.save(buf, 'png')
    return HttpResponse(buf.getvalue(), content_type='image/png')


@require_POST
def verify_code(request):
    submitted = request.POST.get('captcha', '').strip().upper()
    expected = request.session.get('verify_code', '').upper()
    return JsonResponse({'valid': submitted == expected and bool(expected)})


@require_POST
def submit_register(request):
    username = request.POST.get('username', '').strip()
    password = request.POST.get('password', '')
    email = request.POST.get('email', '').strip()
    phone = request.POST.get('phone', '').strip() or None
    sex = request.POST.get('sex', '').strip()

    if not all([username, password, email]):
        return JsonResponse({'code': 400, 'message': 'Required fields are missing.'}, status=400)

    if UserModel.objects.filter(username=username).exists():
        return JsonResponse({'code': 400, 'message': 'Username already exists.'}, status=400)

    if phone and UserModel.objects.filter(phone=phone).exists():
        return JsonResponse({'code': 400, 'message': 'Phone number already exists.'}, status=400)

    user = UserModel.objects.create_user(
        username=username,
        password=password,
        email=email,
        phone=phone,
    )
    user.sex = sex
    user.save(update_fields=['sex'])
    return JsonResponse({'code': 200})


@require_POST
def submit_login(request):
    remember_days = int(request.POST.get('remember', '1'))
    user = auth.authenticate(
        request=request,
        username=request.POST.get('username'),
        password=request.POST.get('password'),
    )
    if user:
        auth.login(request, user)
        request.session.set_expiry(remember_days * 24 * 60 * 60)
        return redirect('videos:home')
    return redirect('users:login')


@login_required(login_url='/users/login/')
def logout_view(request):
    auth.logout(request)
    return redirect('users:login')

@login_required(login_url='/users/login/')
def notification_list(request):
    notifications = UserNotification.objects.filter(
        recipient=request.user
    ).select_related('sender', 'video')
    return render(request, 'notifications.html', {
        'notifications': notifications,
        'show_sidebar': True,
    })

class UserInfoView(LoginRequiredMixin, View):
    login_url = reverse_lazy('users:login')

    def get(self, request):
        return render(request, 'user_info.html')

    def post(self, request):
        current_user = request.user
        current_user.phone = request.POST.get('phone', current_user.phone)
        email = request.POST.get('email', '')
        current_user.email = email or current_user.email
        current_user.sex = request.POST.get('sex', current_user.sex)
        current_user.real_name = request.POST.get('real_name', current_user.real_name)
        current_user.nationality = request.POST.get('nationality', current_user.nationality)
        current_user.city = request.POST.get('city', current_user.city)
        current_user.nickname = request.POST.get('nickname', current_user.nickname)

        age = request.POST.get('age', '')
        if age:
            try:
                current_user.age = int(age)
            except ValueError:
                pass

        icon = request.FILES.get('user_icon')
        if icon:
            if current_user.user_icon and current_user.user_icon.name != 'avatar.jpg':
                current_user.user_icon.delete(save=False)

            filename, processed_icon = process_avatar(icon, current_user.id)
            current_user.user_icon.save(filename, processed_icon, save=False)
        current_user.save()
        return self.get(request)


class UserListView(LoginRequiredMixin, View):
    login_url = reverse_lazy('users:login')

    def get(self, request):
        page_num = request.GET.get('page', 1)
        user_queryset = UserModel.objects.exclude(id=request.user.id)
        paginator = Paginator(user_queryset, 10)

        try:
            page = paginator.page(page_num)
        except PageNotAnInteger:
            page = paginator.page(1)
        except EmptyPage:
            page = paginator.page(paginator.num_pages)

        focus_ids = UserFocusModel.objects.filter(cur_user=request.user).values_list('focus_user_id', flat=True)
        return render(request, 'user_list.html', {
            'user_page': page,
            'page_range': paginator.page_range,
            'current_page': page.number,
            'focus_ids': list(focus_ids),
        })


@require_GET
@login_required(login_url='/users/login/')
def add_focus(request):
    focus_id = request.GET.get('focus_id')
    next_url = request.GET.get('next') or reverse('users:user_list')
    focus_user = get_object_or_404(UserModel, id=focus_id)
    if focus_user.id != request.user.id:
        UserFocusModel.objects.get_or_create(cur_user=request.user, focus_user=focus_user)
        UserNotification.objects.create(
            recipient=focus_user,
            sender=request.user,
            notification_type='follow',
            content=f'{request.user.nickname or request.user.username} followed you.',
        )
    return redirect(next_url)
@require_GET
@login_required(login_url='/users/login/')
def remove_focus(request):
    focus_id = request.GET.get('focus_id')
    next_url = request.GET.get('next') or reverse('users:user_list')
    UserFocusModel.objects.filter(
        cur_user=request.user,
        focus_user_id=focus_id
    ).delete()
    return redirect(next_url)

@require_GET
@login_required(login_url='/users/login/')
def my_focus(request):
    ids = UserFocusModel.objects.filter(cur_user=request.user).values_list('focus_user_id', flat=True)
    user_list = UserModel.objects.filter(id__in=ids)
    return render(request, 'my_focus.html', {'user_list': user_list})

from videos.models import VideoModel

@login_required(login_url='/users/login/')
def user_profile(request, user_id):
    profile_user = get_object_or_404(UserModel, id=user_id)
    videos = VideoModel.objects.filter(
        user=profile_user,
        is_success=True
    ).select_related('user').order_by('-create_time')

    is_following = False
    if request.user != profile_user:
        is_following = UserFocusModel.objects.filter(
            cur_user=request.user,
            focus_user=profile_user
        ).exists()

    return render(request, 'user_profile.html', {
        'profile_user': profile_user,
        'video_list': videos,
        'video_count': videos.count(),
        'is_following': is_following,
        'show_sidebar': True,
    })

def process_avatar(uploaded_file, user_id):
    img = Image.open(uploaded_file).convert("RGB")

    width, height = img.size
    side = min(width, height)
    left = (width - side) // 2
    top = (height - side) // 2
    right = left + side
    bottom = top + side

    img = img.crop((left, top, right, bottom))
    img = img.resize((300, 300))

    buffer = BytesIO()
    img.save(buffer, format="JPEG", quality=90)
    buffer.seek(0)

    filename = f"avatar_{user_id}_{int(time.time())}.jpg"
    return filename, ContentFile(buffer.read())