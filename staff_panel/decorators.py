from django.shortcuts import redirect
from django.contrib import messages

def role_required(*roles):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login_page')

            if not request.user.role or request.user.role.name not in roles:
                return redirect('home')

            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator