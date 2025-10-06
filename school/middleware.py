# middleware.py
from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings

class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        login_url = reverse('login')
        signup_url = reverse('signup')
        guest_login_url = reverse('guest_login')
        
        # Allow access to media files without authentication
        if request.path.startswith('/media/'):
            return self.get_response(request)
        
        # Allow access to static files without authentication
        if request.path.startswith('/static/'):
            return self.get_response(request)
        
        # Allow access to admin login
        if request.path.startswith('/admin/'):
            return self.get_response(request)

        # agar user login nahi hai aur request login/signup/guest-login page ki nahi hai
        if not request.user.is_authenticated and request.path not in [login_url, signup_url, guest_login_url]:
            return redirect('login')

        return self.get_response(request)
