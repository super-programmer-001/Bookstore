from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import render, redirect
from rest_framework import generics, permissions
from rest_framework_simplejwt.views import TokenObtainPairView
from .forms import RegisterForm, LoginForm
from .models import Role
from .serializers import RegisterSerializer, LoginSerializer
from logs.services import create_audit_log


# Регистрация пользователя
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

# Авторизация пользователя
class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer

# Страница регистрации
def register_page(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            client_role, _ = Role.objects.get_or_create(
                name="Клиент",
                defaults={"description": "Внешний пользователь системы"}
            )

            user = form.save(commit=False)
            user.role = client_role
            user.save()
            create_audit_log(
                user,
                "Регистрация",
                "Пользователь",
                user.id,
                f"Пользователь {user.email} зарегистрировался"
            )

            login(request, user)
            messages.success(request, "Регистрация прошла успешно")
            return redirect("home")
    else:
        form = RegisterForm()

    return render(request, "users/register.html", {"form": form})


# Страница авторизации
def login_page(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data["user"]
            login(request, user)
            create_audit_log(
                user,
                "Авторизация",
                "Пользователь",
                user.id,
                f"Пользователь {user.email} вошел в систему"
            )
            messages.success(request, "Вы успешно вошли в аккаунт")
            return redirect("home")
    else:
        form = LoginForm()

    return render(request, "users/login.html", {"form": form})


# Выход
def logout_page(request):
    if request.user.is_authenticated:
        user = request.user
        user_id = user.id
        user_email = user.email
    create_audit_log(
        request.user,
        "Выход",
        "Пользователь",
        request.user.id,
        f"Пользователь {request.user.email} зарегистрировался"
    )
    logout(request)
    messages.info(request, "Вы вышли из аккаунта")
    return redirect("login_page")