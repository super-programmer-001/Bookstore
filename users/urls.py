from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

from .views import (
    RegisterView,
    LoginView,
    register_page,
    login_page,
    logout_page,
)

urlpatterns = [
    # страницы сайта
    path("register-page/", register_page, name="register_page"),
    path("login-page/", login_page, name="login_page"),
    path("logout/", logout_page, name="logout_page"),

    # API
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="api_login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("token/verify/", TokenVerifyView.as_view(), name="token_verify"),
]