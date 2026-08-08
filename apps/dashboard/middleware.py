from django.contrib.auth.models import User
from django.shortcuts import redirect
from django.urls import reverse

EXEMPT_PREFIXES = ('/static/', '/media/')


class ForceSuperuserSetupMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        setup_url = reverse('dashboard:setup')
        path = request.path

        if path == setup_url or path.startswith(EXEMPT_PREFIXES):
            return self.get_response(request)

        if not User.objects.filter(is_superuser=True).exists():
            return redirect(setup_url)

        return self.get_response(request)
