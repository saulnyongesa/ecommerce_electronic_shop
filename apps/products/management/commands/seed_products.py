import io
import random
from datetime import timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from apps.products.models import Category, Product

PLACEHOLDER_COLORS = [
    (11, 168, 74), (8, 122, 55), (30, 58, 95), (230, 57, 70),
    (255, 159, 28), (76, 60, 133), (23, 43, 77), (0, 121, 140),
]

CATEGORY_CONFIG = {
    'phones': {
        'brands': ['Zenith', 'Pulse', 'Nova', 'Orbit', 'Vertex', 'Halcyon'],
        'series': ['X', 'S', 'Edge', 'Prime', 'Air', 'Max'],
        'price_range': (100, 1500),
        'label': 'PHONE',
    },
    'computers': {
        'brands': ['Vertex', 'Orion', 'Quantum', 'Aegis', 'Titan', 'Apex'],
        'series': ['ProBook', 'Tower', 'UltraSlim', 'Workstation', 'Studio'],
        'price_range': (250, 3000),
        'label': 'PC',
    },
    'spare-parts': {
        'items': [
            'Replacement Battery', 'LCD Screen Assembly', 'USB-C Charging Port',
            '128GB SSD Upgrade Kit', '8GB RAM Module', 'Laptop Keyboard',
            'Cooling Fan', 'Motherboard Ribbon Cable', '65W Power Adapter',
            'Camera Module', 'Speaker Assembly', 'Charging Cable',
        ],
        'price_range': (2, 150),
        'label': 'PART',
    },
    'accessories': {
        'items': [
            'Wireless Bluetooth Earbuds', 'Tempered Glass Screen Protector',
            '10000mAh Power Bank', 'Phone Case', 'Laptop Sleeve',
            'USB-C Hub Adapter', 'Wireless Mouse', 'Mechanical Keyboard',
            'Bluetooth Speaker', 'Phone Stand', 'Car Charger', 'Cable Organizer',
        ],
        'price_range': (5, 200),
        'label': 'ACC',
    },
}

SPEC_BLURBS = {
    'phones': [
        '6.5" display, 128GB storage, dual SIM support.',
        '5000mAh battery with fast charging and a 50MP main camera.',
        '8GB RAM and a smooth 90Hz display for everyday multitasking.',
    ],
    'computers': [
        'Fast multi-core processor, 16GB RAM, 512GB SSD for quick boot times.',
        '15.6" full HD display with a backlit keyboard.',
        'Dedicated graphics support for light gaming and creative work.',
    ],
    'spare-parts': [
        'Compatible with a wide range of popular device models.',
        'OEM-grade quality, tested for reliable long-term performance.',
        'Includes everything needed for a straightforward installation.',
    ],
    'accessories': [
        'Lightweight, portable design that fits any bag.',
        'Durable materials built to withstand daily wear and tear.',
        'Compatible with most modern devices out of the box.',
    ],
}

DESCRIPTION_TEMPLATES = [
    'The {name} delivers reliable performance for everyday use, combining solid build quality with a competitive price point.',
    'Designed for durability and convenience, the {name} is a great choice for anyone upgrading their setup.',
    'The {name} offers dependable functionality backed by our standard warranty and fast delivery.',
    'A popular pick among customers, the {name} balances quality and affordability.',
    'Get more done with the {name} -- built to handle daily tasks with ease.',
]

CREATED_AT_OFFSETS_DAYS = [1, 3, 7, 10, 20, 45, 90, 200, 400]
CREATED_AT_WEIGHTS = [10, 10, 10, 10, 15, 15, 15, 10, 5]


def generate_name(category_slug, config, category_name):
    if 'brands' in config:
        brand = random.choice(config['brands'])
        series = random.choice(config['series'])
        model_number = random.randint(1, 99)
        return f'{brand} {series} {model_number}'
    if 'items' in config:
        item = random.choice(config['items'])
        variant = random.choice(['', '', ' Pro', ' Lite', ' Plus', ' 2.0'])
        return f'{item}{variant}'.strip()
    return f'{category_name} Item {random.randint(1, 9999)}'


def generate_description(name, category_slug):
    text = random.choice(DESCRIPTION_TEMPLATES).format(name=name)
    blurbs = SPEC_BLURBS.get(category_slug)
    if blurbs:
        text += ' ' + random.choice(blurbs)
    return text


def generate_placeholder_image_bytes(label, color):
    image = Image.new('RGB', (500, 500), color)
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype('arial.ttf', 56)
    except OSError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), label, font=font)
    width, height = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((500 - width) / 2, (500 - height) / 2), label, fill=(255, 255, 255), font=font)
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    return buffer.getvalue()


class Command(BaseCommand):
    help = 'Seed the database with realistic test products (names, prices, descriptions, images).'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=1200, help='Number of products to create (default: 1200)')
        parser.add_argument('--clear', action='store_true', help='Delete all existing products before seeding')

    def handle(self, *args, **options):
        count = options['count']

        categories = list(Category.objects.all())
        if not categories:
            self.stdout.write(self.style.ERROR(
                'No categories found. Run "python manage.py migrate" first (categories are seeded by a data migration).'
            ))
            return

        if options['clear']:
            deleted, _ = Product.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'Deleted {deleted} existing products.'))

        image_paths_by_category = self._build_placeholder_images(categories)

        now = timezone.now()
        used_slugs = set(Product.objects.values_list('slug', flat=True))
        products = []
        intended_created_at = []

        for _ in range(count):
            category = random.choice(categories)
            config = CATEGORY_CONFIG.get(category.slug, {'price_range': (10, 200)})

            name = generate_name(category.slug, config, category.name)
            base_slug = slugify(name)
            slug = base_slug
            suffix = 1
            while slug in used_slugs:
                suffix += 1
                slug = f'{base_slug}-{suffix}'
            used_slugs.add(slug)

            low, high = config.get('price_range', (10, 200))
            price = Decimal(random.randint(low * 100, high * 100)) / 100

            stock_quantity = 0 if random.random() < 0.1 else random.randint(1, 500)
            is_active = random.random() > 0.05

            offset_days = random.choices(CREATED_AT_OFFSETS_DAYS, weights=CREATED_AT_WEIGHTS)[0]
            created_at = now - timedelta(days=offset_days)

            image_path = random.choice(image_paths_by_category[category.slug])

            products.append(Product(
                name=name,
                slug=slug,
                category=category,
                description=generate_description(name, category.slug),
                price=price,
                stock_quantity=stock_quantity,
                image=image_path,
                is_active=is_active,
            ))
            intended_created_at.append(created_at)

        with transaction.atomic():
            Product.objects.bulk_create(products, batch_size=500)
            self._apply_created_at(products, intended_created_at)

        self.stdout.write(self.style.SUCCESS(f'Created {len(products)} test products.'))

    def _apply_created_at(self, products, intended_created_at):
        # bulk_create's INSERT re-runs each auto_now_add/auto_now field's
        # pre_save(), which forces created_at/updated_at back to "now" on
        # both the row and the in-memory instance regardless of what was
        # set beforehand -- only a separate .update() actually persists a
        # custom value. Grouped by exact timestamp to keep this to a
        # handful of UPDATE queries instead of one per product.
        groups = {}
        for product, created_at in zip(products, intended_created_at):
            groups.setdefault(created_at, []).append(product.pk)
        for created_at, pks in groups.items():
            Product.objects.filter(pk__in=pks).update(created_at=created_at, updated_at=created_at)

    def _build_placeholder_images(self, categories):
        image_paths_by_category = {}
        for category in categories:
            config = CATEGORY_CONFIG.get(category.slug, {})
            label = config.get('label', category.name[:4].upper())
            paths = []
            for index, color in enumerate(PLACEHOLDER_COLORS):
                path = f'products/placeholders/{category.slug}-{index}.png'
                if not default_storage.exists(path):
                    content = generate_placeholder_image_bytes(label, color)
                    default_storage.save(path, ContentFile(content))
                paths.append(path)
            image_paths_by_category[category.slug] = paths
        return image_paths_by_category
