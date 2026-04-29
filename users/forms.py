import re

from django import forms
from django.contrib.auth import get_user_model, authenticate

User = get_user_model()


class RegisterForm(forms.ModelForm):
    email = forms.EmailField(
        label="Email",
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Введите email",
            "required": True
        })
    )

    username = forms.CharField(
        label="Логин",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Введите логин",
            "required": True
        })
    )

    first_name = forms.CharField(
        label="Имя",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Введите имя",
            "required": True
        })
    )

    last_name = forms.CharField(
        label="Фамилия",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Введите фамилию",
            "required": True
        })
    )

    patronymic = forms.CharField(
        label="Отчество",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Введите отчество",
            "required": True
        })
    )

    password = forms.CharField(
        label="Пароль",
        min_length=8,
        required=True,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Введите пароль",
            "required": True
        })
    )

    password2 = forms.CharField(
        label="Подтвердите пароль",
        required=True,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Повторите пароль",
            "required": True
        })
    )

    class Meta:
        model = User
        fields = [
            "email",
            "username",
            "first_name",
            "last_name",
            "patronymic",
        ]

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip()

        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует")

        return email

    def clean_username(self):
        username = self.cleaned_data.get("username", "").strip()

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Пользователь с таким логином уже существует")

        return username

    def clean_first_name(self):
        first_name = self.cleaned_data.get("first_name", "").strip()

        if len(first_name) < 2:
            raise forms.ValidationError("Имя должно содержать минимум 2 символа")

        if not re.fullmatch(r"[А-Яа-яA-Za-zЁё\-]+", first_name):
            raise forms.ValidationError("Имя может содержать только буквы и дефис")

        return first_name

    def clean_last_name(self):
        last_name = self.cleaned_data.get("last_name", "").strip()

        if len(last_name) < 2:
            raise forms.ValidationError("Фамилия должна содержать минимум 2 символа")

        if not re.fullmatch(r"[А-Яа-яA-Za-zЁё\-]+", last_name):
            raise forms.ValidationError("Фамилия может содержать только буквы и дефис")

        return last_name

    def clean_patronymic(self):
        patronymic = self.cleaned_data.get("patronymic", "").strip()

        if len(patronymic) < 2:
            raise forms.ValidationError("Отчество должно содержать минимум 2 символа")

        if not re.fullmatch(r"[А-Яа-яA-Za-zЁё\-]+", patronymic):
            raise forms.ValidationError("Отчество может содержать только буквы и дефис")

        return patronymic

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password2 = cleaned_data.get("password2")

        if password and password2 and password != password2:
            raise forms.ValidationError("Пароли не совпадают")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)

        first_name = self.cleaned_data.get("first_name", "").strip()
        last_name = self.cleaned_data.get("last_name", "").strip()
        patronymic = self.cleaned_data.get("patronymic", "").strip()

        user.email = self.cleaned_data.get("email", "").strip()
        user.username = self.cleaned_data.get("username", "").strip()
        user.first_name = first_name
        user.last_name = last_name
        user.patronymic = patronymic
        user.full_name = f"{last_name} {first_name} {patronymic}".strip()

        user.set_password(self.cleaned_data["password"])

        if commit:
            user.save()

        return user


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Введите email"
        })
    )
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Введите пароль"
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")

        if email and password:
            user = authenticate(username=email, password=password)
            if not user:
                raise forms.ValidationError("Неверный email или пароль")
            if not user.is_active:
                raise forms.ValidationError("Пользователь заблокирован")

            cleaned_data["user"] = user

        return cleaned_data