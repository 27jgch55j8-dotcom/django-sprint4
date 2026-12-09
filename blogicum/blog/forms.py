from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import models

from .models import Category, Comment, Location, Post

User = get_user_model()


class PostForm(forms.ModelForm):
    """Форма создания и редактирования публикации."""

    class Meta:
        model = Post
        fields = (
            "title",
            "text",
            "pub_date",
            "location",
            "category",
            "image",
        )
        widgets = {
            "pub_date": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pub_date"].input_formats = (
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
        )
        # Новые категории и местоположения создаёт только администратор,
        # поэтому в форме доступны лишь уже существующие опубликованные
        # объекты (и текущие значения, выбранные в публикации ранее).
        self.fields["category"].queryset = self._published_or_current(
            "category", Category,
        )
        self.fields["location"].queryset = self._published_or_current(
            "location", Location,
        )

    def _published_or_current(self, field_name: str, model):
        """Опубликованные объекты плюс текущее значение публикации."""
        current = getattr(self.instance, field_name, None)
        if current is not None and not current.is_published:
            return model.objects.filter(
                models.Q(is_published=True) | models.Q(pk=current.pk)
            )
        return model.objects.filter(is_published=True)


class CommentForm(forms.ModelForm):
    """Форма создания и редактирования комментария."""

    class Meta:
        model = Comment
        fields = ("text",)
        widgets = {
            "text": forms.Textarea(attrs={"cols": 40, "rows": 3}),
        }
        labels = {"text": ""}


class RegistrationForm(UserCreationForm):
    """Форма регистрации нового пользователя."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")
        labels = {
            "username": "Логин",
            "first_name": "Имя",
            "last_name": "Фамилия",
            "email": "Адрес электронной почты",
        }
        help_texts = {
            "username": (
                "Обязательное поле. Не более 150 символов. "
                "Разрешены буквы, цифры и символы @/./+/-/_."
            ),
        }


class ProfileEditForm(forms.ModelForm):
    """Форма редактирования профиля пользователя."""

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")
        labels = {
            "username": "Логин",
            "first_name": "Имя",
            "last_name": "Фамилия",
            "email": "Адрес электронной почты",
        }
