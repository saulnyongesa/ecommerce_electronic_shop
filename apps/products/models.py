import uuid

from django.db import models
from django.utils.text import slugify


def unique_slug(model, name, instance_pk=None):
    base_slug = slugify(name)
    slug = base_slug
    suffix = 1
    queryset = model.objects.exclude(pk=instance_pk) if instance_pk else model.objects.all()
    while queryset.filter(slug=slug).exists():
        suffix += 1
        slug = f'{base_slug}-{suffix}'
    return slug


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text='Bootstrap icon class, e.g. bi-phone')

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Category, self.name, self.pk)
        super().save(*args, **kwargs)


class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Product, self.name)
        super().save(*args, **kwargs)


MAX_GALLERY_IMAGES = 5


class ProductImage(models.Model):
    """Additional gallery images shown on the storefront product page,
    separate from Product.image (the cover/thumbnail used everywhere else --
    category grids, cards, dashboard list). Capped at MAX_GALLERY_IMAGES via
    the dashboard's inline formset (max_num), not a DB constraint -- this is
    an admin-only form, not a place that needs to defend against concurrent
    writers racing past the limit.
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/gallery/')
    position = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['position', 'created_at']

    def __str__(self):
        return f'{self.product.name} image {self.pk}'


class ProductView(models.Model):
    """One row per (product, viewer, calendar day) -- the get_or_create in
    apps.products.tracking.record_product_view() is what actually enforces
    "don't count the same viewer twice in a day," this unique_together is
    the DB-level backstop.

    viewer_key (not a nullable `user` FK) is what the uniqueness is scoped
    to: a nullable FK would let SQL's NULL-is-never-equal-to-NULL semantics
    silently defeat the whole point of this table for every anonymous
    visitor, since every anonymous row would have user=NULL. `user` is
    kept alongside purely for dashboard display/analytics convenience.
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='view_events')
    user = models.ForeignKey(
        'auth.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='product_views',
    )
    viewer_key = models.CharField(max_length=150)
    viewed_on = models.DateField(auto_now_add=True, db_index=True)

    class Meta:
        unique_together = ('product', 'viewer_key', 'viewed_on')
