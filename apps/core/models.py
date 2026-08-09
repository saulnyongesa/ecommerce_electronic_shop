import io

from django.core.files.base import ContentFile
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from PIL import Image

THEME_CHOICES = [
    ('light', 'Light'),
    ('dark', 'Dark'),
    ('blue', 'Blue'),
]

FAVICON_SIZE = (32, 32)
LOGO_WEBP_MAX_EDGE = 512

hex_color_validator = RegexValidator(
    regex=r'^#[0-9a-fA-F]{6}$',
    message='Enter a hex color code, e.g. #0BA84A.',
)


class SiteSettings(models.Model):
    company_name = models.CharField(max_length=200, default='Electronic Shop')
    bio = models.TextField(blank=True)
    tel = models.CharField(max_length=50, blank=True)
    whatsapp = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)

    logo = models.ImageField(upload_to='branding/', blank=True)
    favicon = models.ImageField(upload_to='branding/', blank=True, editable=False)
    logo_webp = models.ImageField(upload_to='branding/', blank=True, editable=False)

    theme = models.CharField(max_length=20, choices=THEME_CHOICES, default='light')

    mpesa_enabled = models.BooleanField(
        default=False,
        help_text='Offer M-Pesa as a checkout payment option. Credentials are still read from '
                   'environment variables regardless of this setting -- this only controls whether '
                   'customers are offered the option.',
    )

    # Storefront colour overrides -- defaults match the hardcoded brand
    # colours already in static/css/main.css, so an untouched install
    # renders identically to before these fields existed.
    menu_color = models.CharField(max_length=7, default='#0BA84A', validators=[hex_color_validator])
    footer_color = models.CharField(max_length=7, default='#14181C', validators=[hex_color_validator])
    button_color = models.CharField(max_length=7, default='#0BA84A', validators=[hex_color_validator])

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return self.company_name

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *args, **kwargs):
        self.pk = 1

        logo_changed = False
        if SiteSettings.objects.filter(pk=1).exists():
            previous = SiteSettings.objects.get(pk=1)
            logo_changed = previous.logo.name != self.logo.name
        elif self.logo:
            logo_changed = True

        if logo_changed and self.logo:
            self._generate_favicon()
            self._generate_logo_webp()

        super().save(*args, **kwargs)

    def _generate_favicon(self):
        image = Image.open(self.logo).convert('RGBA')
        image = image.resize(FAVICON_SIZE)
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        self.favicon.save('favicon.png', ContentFile(buffer.getvalue()), save=False)

    def _generate_logo_webp(self):
        image = Image.open(self.logo).convert('RGBA')
        image.thumbnail((LOGO_WEBP_MAX_EDGE, LOGO_WEBP_MAX_EDGE))
        buffer = io.BytesIO()
        image.save(buffer, format='WEBP')
        self.logo_webp.save('logo.webp', ContentFile(buffer.getvalue()), save=False)


class Promotion(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='promotions/', blank=True)
    link_url = models.CharField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)
    start_at = models.DateTimeField(null=True, blank=True, help_text='Leave blank to start immediately.')
    end_at = models.DateTimeField(null=True, blank=True, help_text='Leave blank to run indefinitely.')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # -pk as a tiebreaker: two rows created within the same DB
        # timestamp-storage resolution (e.g. two admin actions a
        # millisecond apart, or a bulk import) would otherwise sort in
        # whatever order the DB happens to return ties, which isn't
        # actually "most recent" and isn't stable across queries either.
        ordering = ['-created_at', '-pk']

    def __str__(self):
        return self.title

    @classmethod
    def current(cls):
        """The promotion shown in the home page hero, if any -- is_active
        plus within its optional start/end window. Falls back to the
        most-viewed/best-sellers CTA (apps.core.views.home) when this
        returns None."""
        now = timezone.now()
        return (
            cls.objects.filter(is_active=True)
            .filter(models.Q(start_at__isnull=True) | models.Q(start_at__lte=now))
            .filter(models.Q(end_at__isnull=True) | models.Q(end_at__gte=now))
            .first()
        )
