"""Наполняет базу демонстрационными данными."""
import random
from datetime import timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from blog.models import Category, Comment, Location, Post

User = get_user_model()


CATEGORIES = [
    ("День как день", "routine",
     "У вас убежало молоко? Вы отразили атаку инопланетян, как и позавчера? "
     "Расскажите, как проходят ваши самые обычные дни."),
    ("Здоровье", "health",
     "Как сохранить физическое здоровье, не растеряв душевного спокойствия? "
     "Истории о спорте и ЗОЖ, о болезнях и выздоровлениях."),
    ("Наблюдения", "details",
     "Мир полон важными событиями и деталями, о которых не пишут в газетах. "
     "Рассказывайте здесь обо всём, что видите вокруг себя!"),
    ("Посиделки", "party",
     "Вечеринки, встречи, симпозиумы и дискуссии — обо всём этом пишите "
     "в категории «Посиделки»."),
    ("Путешествия", "travel",
     "Пишите, читайте и обсуждайте рассказы о путешествиях. Здесь рады всем, "
     "кто любит странствия и дорожные байки."),
    ("Работа", "work",
     "Расскажите о своей работе и о том, что вы делаете сейчас. Это категория "
     "для публикаций трудоголиков-экстравертов."),
]

LOCATIONS = ["Байона", "Биарриц", "Мелихово", "Монте-Карло", "Москва",
             "Никольское-Обольяниново", "Ницца", "Париж", "Петербург",
             "Серпухов", "Тверь", "Торжок"]

PALETTES = [
    ((43, 87, 151), (255, 214, 102)),
    ((153, 63, 92), (255, 236, 210)),
    ((32, 108, 84), (240, 247, 226)),
    ((88, 61, 145), (232, 226, 247)),
    ((168, 92, 46), (253, 236, 216)),
    ((38, 68, 90), (214, 236, 245)),
    ((120, 122, 60), (248, 247, 224)),
    ((28, 28, 34), (196, 199, 206)),
]

POSTS = [
    ("Обед", "Обед у В. А. Морозовой. Были Чупров, Соболевский, "
             "Бламберг, Саблин и я."),
    ("Блины", "Масленица. Ели блины с икрой и сметаной, пили чай "
              "из самовара."),
    ("Собрались в редакции", "Собрались в редакции «Русской мысли», "
                             "долго спорили о новом номере."),
    ("Любительский спектакль", "Играли «Медведя». Публика смеялась "
                               "и вызывала на бис."),
    ("Первый снег", "Утром выпал снег, и всё вокруг стало белым "
                    "и тихим."),
    ("Прогулка по набережной", "Долго гуляли у воды, солнце садилось "
                               "за крыши, было очень хорошо."),
    ("Книги и кофе", "Весь вечер читал новый роман и пил кофе "
                     "с корицей."),
    ("Разговор о будущем", "Долгий разговор о планах, мечтах "
                           "и маленьких шагах к ним."),
]


def generate_image(index: int, title: str) -> ContentFile:
    """Рисует простое демонстрационное изображение для публикации."""
    width, height = 800, 450
    background, accent = PALETTES[index % len(PALETTES)]
    image = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)
    for _ in range(14):
        x0 = random.randint(-120, width)
        y0 = random.randint(-120, height)
        radius = random.randint(40, 220)
        shade = tuple(
            min(255, max(0, channel + random.randint(-35, 35)))
            for channel in background
        )
        draw.ellipse(
            (x0, y0, x0 + radius, y0 + radius), fill=shade
        )
    draw.rectangle((0, height - 150, width, height), fill=accent)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40
        )
    except OSError:
        font = ImageFont.load_default()
    draw.text((36, height - 108), title[:32], fill=background, font=font)

    stream = BytesIO()
    image.save(stream, format="JPEG", quality=85)
    return ContentFile(stream.getvalue(), name=f"post_{index:02d}.jpg")


COMMENTS = [
    "Замечательная история, спасибо!",
    "Очень живо написано, будто сам там побывал.",
    "А продолжение будет?",
    "Перечитал дважды — отличный слог.",
    "Согласен с каждым словом.",
    "Спасибо за подробности, это очень интересно.",
    "Какая тонкая наблюдательность!",
    "Поделюсь ссылкой с друзьями.",
]


class Command(BaseCommand):
    help = "Создаёт демонстрационные категории, места, авторов и публикации."

    @transaction.atomic
    def handle(self, *args, **options):
        random.seed(42)

        categories = []
        for title, slug, description in CATEGORIES:
            category, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    "title": title,
                    "description": description,
                    "is_published": True,
                },
            )
            categories.append(category)

        locations = []
        for name in LOCATIONS:
            location, _ = Location.objects.get_or_create(
                name=name, defaults={"is_published": True}
            )
            locations.append(location)

        authors = []
        for username, first_name, last_name in (
            ("leo", "Лев", "Толстой"),
            ("anton", "Антон", "Чехов"),
            ("alex", "Александр", "Островский"),
        ):
            author, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": f"{username}@example.com",
                },
            )
            authors.append(author)

        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@example.com",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password("admin")
            admin.save()

        now = timezone.now()
        for index, (title, text) in enumerate(POSTS):
            author = authors[index % len(authors)]
            post, created = Post.objects.get_or_create(
                title=title,
                author=author,
                defaults={
                    "text": text,
                    "pub_date": now - timedelta(days=index + 1),
                    "category": categories[index % len(categories)],
                    "location": locations[index % len(locations)],
                    "is_published": True,
                },
            )
            if created:
                # У каждой третьей публикации оставляем пост без картинки.
                if index % 3 != 2:
                    post.image.save(
                        f"post_{index:02d}.jpg",
                        generate_image(index, title),
                        save=True,
                    )
                for comment_index in range(random.choice([1, 2, 3])):
                    Comment.objects.create(
                        post=post,
                        author=authors[
                            (index + comment_index + 1) % len(authors)
                        ],
                        text=random.choice(COMMENTS),
                    )

        self.stdout.write(
            self.style.SUCCESS(
                "Демонстрационные данные созданы: "
                f"{Category.objects.count()} категорий, "
                f"{Post.objects.count()} публикаций."
            )
        )
