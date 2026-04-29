from django.contrib.auth import get_user_model, authenticate
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Role

User = get_user_model()
# Регистрация пользователя
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    patronymic = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = (
            "email",
            "username",
            "first_name",
            "last_name",
            "patronymic",
            "password",
            "password2",
        )

    def create(self, validated_data):
        validated_data.pop("password2")

        client_role, _ = Role.objects.get_or_create(
            name="Клиент",
            defaults={"description": "Внешний пользователь системы"}
        )

        first_name = validated_data["first_name"].strip()
        last_name = validated_data["last_name"].strip()
        patronymic = validated_data.get("patronymic", "").strip()

        full_name = f"{last_name} {first_name} {patronymic}".strip()

        user = User(
            email=validated_data["email"],
            username=validated_data["username"],
            first_name=first_name,
            last_name=last_name,
            patronymic=patronymic,
            full_name=full_name,
            role=client_role,
        )

        user.set_password(validated_data["password"])
        user.save()
        return user

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Пароли не совпадают"})
        return attrs

class UserSerializer(serializers.ModelSerializer):
    role = serializers.StringRelatedField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "patronymic",
            "full_name",
            "role",
            "created_at",
        )

# Авторизация пользователя
class LoginSerializer(TokenObtainPairSerializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    username_field = User.EMAIL_FIELD

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        user = authenticate(
            request=self.context.get("request"),
            username=email,
            password=password,
        )

        if not user:
            raise serializers.ValidationError("Неверный email или пароль")

        if not user.is_active:
            raise serializers.ValidationError("Пользователь временно недоступен или заблокирован")

        refresh = self.get_token(user)

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "patronymic": getattr(user, "patronymic", ""),
                "full_name": user.full_name,
                "role": user.role.name if user.role else None,
            }
        }

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email
        token["role"] = user.role.name if user.role else None
        token["full_name"] = user.full_name
        return token