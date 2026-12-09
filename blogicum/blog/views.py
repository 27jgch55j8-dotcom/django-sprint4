from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, reverse
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)
from django.views.generic.edit import FormMixin

from .forms import (
    CommentForm,
    PostForm,
    ProfileEditForm,
    RegistrationForm,
)
from .models import Category, Comment, Post

User = get_user_model()

POSTS_PER_PAGE = 10


class IndexView(ListView):
    """Главная страница: лента опубликованных публикаций."""

    model = Post
    template_name = "blog/index.html"
    paginate_by = POSTS_PER_PAGE

    def get_queryset(self):
        return (
            Post.objects.published()
            .select_related("author", "category", "location")
            .with_comment_count()
            .order_by("-pub_date")
        )


class CategoryPostsView(ListView):
    """Публикации выбранной категории."""

    model = Post
    template_name = "blog/category.html"
    paginate_by = POSTS_PER_PAGE

    def get_category(self):
        if not hasattr(self, "_category"):
            self._category = get_object_or_404(
                Category,
                slug=self.kwargs["category_slug"],
                is_published=True,
            )
        return self._category

    def get_queryset(self):
        return (
            Post.objects.published()
            .filter(category=self.get_category())
            .select_related("author", "category", "location")
            .with_comment_count()
            .order_by("-pub_date")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["category"] = self.get_category()
        return context


class ProfileView(ListView):
    """Страница пользователя и его публикации."""

    model = Post
    template_name = "blog/profile.html"
    paginate_by = POSTS_PER_PAGE

    def get_profile(self):
        if not hasattr(self, "_profile"):
            self._profile = get_object_or_404(
                User,
                username=self.kwargs["username"],
            )
        return self._profile

    def get_queryset(self):
        posts = (
            Post.objects.filter(author=self.get_profile())
            .select_related("author", "category", "location")
            .with_comment_count()
            .order_by("-pub_date")
        )
        if self.request.user != self.get_profile():
            posts = posts.published()
        return posts

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["profile"] = self.get_profile()
        return context


class PostDetailView(FormMixin, DetailView):
    """Отдельная страница публикации с формой комментария."""

    model = Post
    template_name = "blog/detail.html"
    form_class = CommentForm

    def get_queryset(self):
        posts = Post.objects.select_related(
            "author", "category", "location"
        )
        user = self.request.user
        if user.is_authenticated:
            return posts.filter(
                Q(author=user)
                | Q(
                    is_published=True,
                    category__is_published=True,
                    pub_date__lte=timezone.now(),
                )
            )
        return posts.published()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comments"] = self.object.comments.select_related(
            "author"
        ).order_by("created_at")
        return context

    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('login')}?next={request.path}")
        self.object = self.get_object()
        form = self.get_form()
        if form.is_valid():
            return self.form_valid(form)
        return self.form_invalid(form)

    def form_valid(self, form):
        comment = form.save(commit=False)
        comment.author = self.request.user
        comment.post = self.object
        comment.save()
        return redirect(self.object.get_absolute_url())


class PostCreateView(LoginRequiredMixin, CreateView):
    """Создание новой публикации."""

    model = Post
    form_class = PostForm
    template_name = "blog/create.html"

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            "blog:profile",
            kwargs={"username": self.request.user.username},
        )


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование публикации. Доступно только её автору."""

    model = Post
    form_class = PostForm
    template_name = "blog/create.html"

    def test_func(self):
        return self.get_object().author == self.request.user

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect("blog:post_detail", pk=self.kwargs["pk"])
        return super().handle_no_permission()

    def get_success_url(self):
        return reverse("blog:post_detail", kwargs={"pk": self.object.pk})


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление публикации. Доступно только её автору."""

    model = Post
    template_name = "blog/create.html"
    success_url = reverse_lazy("blog:index")

    def test_func(self):
        return self.get_object().author == self.request.user

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect("blog:post_detail", pk=self.kwargs["pk"])
        return super().handle_no_permission()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Для страницы подтверждения переиспользуется шаблон blog/create.html,
        # которому нужен доступ к полям публикации через `form.instance`.
        context["form"] = PostForm(instance=self.object)
        return context


class CommentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование комментария. Доступно только его автору."""

    model = Comment
    form_class = CommentForm
    template_name = "blog/comment.html"
    pk_url_kwarg = "comment_id"

    def get_queryset(self):
        return Comment.objects.filter(post_id=self.kwargs["post_id"])

    def test_func(self):
        return self.get_object().author == self.request.user

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect(
                "blog:post_detail", pk=self.kwargs["post_id"]
            )
        return super().handle_no_permission()

    def get_success_url(self):
        return reverse(
            "blog:post_detail", kwargs={"pk": self.kwargs["post_id"]}
        )


class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление комментария. Доступно только его автору."""

    model = Comment
    template_name = "blog/comment.html"
    pk_url_kwarg = "comment_id"

    def get_queryset(self):
        return Comment.objects.filter(post_id=self.kwargs["post_id"])

    def test_func(self):
        return self.get_object().author == self.request.user

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect(
                "blog:post_detail", pk=self.kwargs["post_id"]
            )
        return super().handle_no_permission()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comment"] = self.object
        return context

    def get_success_url(self):
        return reverse(
            "blog:post_detail", kwargs={"pk": self.kwargs["post_id"]}
        )


class ProfileEditView(LoginRequiredMixin, UpdateView):
    """Редактирование собственного профиля."""

    model = User
    form_class = ProfileEditForm
    template_name = "blog/user.html"

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse(
            "blog:profile",
            kwargs={"username": self.request.user.username},
        )


class RegistrationView(CreateView):
    """Регистрация нового пользователя."""

    form_class = RegistrationForm
    template_name = "registration/registration_form.html"
    success_url = reverse_lazy("login")
