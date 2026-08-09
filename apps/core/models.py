import io

from django.core.files.base import ContentFile
from django.db import models
from PIL import Image

THEME_CHOICES = [
    ('light', 'Light'),
    ('dark', 'Dark'),
    ('blue', 'Blue'),
]

FAVICON_SIZE = (32, 32)
LOGO_WEBP_MAX_EDGE = 512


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
