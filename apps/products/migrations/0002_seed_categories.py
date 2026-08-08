from django.db import migrations

SEED_CATEGORIES = [
    {'name': 'Phones', 'slug': 'phones', 'icon': 'bi-phone'},
    {'name': 'Computers', 'slug': 'computers', 'icon': 'bi-laptop'},
    {'name': 'Spare Parts', 'slug': 'spare-parts', 'icon': 'bi-cpu'},
    {'name': 'Accessories', 'slug': 'accessories', 'icon': 'bi-earbuds'},
]


def seed_categories(apps, schema_editor):
    Category = apps.get_model('products', 'Category')
    for entry in SEED_CATEGORIES:
        Category.objects.get_or_create(slug=entry['slug'], defaults=entry)


def remove_seeded_categories(apps, schema_editor):
    Category = apps.get_model('products', 'Category')
    Category.objects.filter(slug__in=[c['slug'] for c in SEED_CATEGORIES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('products', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_categories, remove_seeded_categories),
    ]
