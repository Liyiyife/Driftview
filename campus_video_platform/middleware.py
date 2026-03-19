
import time

from videos.models import OperatorLogModel


class OperatorLogsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request._request_start_time = time.time()
        response = self.get_response(request)

        if request.path.startswith('/static/') or request.path.startswith('/media/'):
            return response

        user_name = request.user.username if getattr(request, 'user', None) and request.user.is_authenticated else 'anonymous'
        duration = int((time.time() - getattr(request, '_request_start_time', time.time())) * 1000)

        OperatorLogModel.objects.create(
            ip_addr=request.META.get('REMOTE_ADDR', ''),
            method=request.method,
            user_name=user_name,
            path=request.path,
            duration=duration,
            response_type=response.__class__.__name__,
            status=response.status_code,
            is_success=200 <= response.status_code < 400,
        )
        return response
