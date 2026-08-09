from django.utils import timezone

from apps.products.models import ProductView


def _viewer_key(request):
    if request.user.is_authenticated:
        return f'user:{request.user.pk}'
    if not request.session.session_key:
        request.session.save()
    return f'session:{request.session.session_key}'


def record_product_view(request, product):
    """Records one view for (product, viewer, today) -- a no-op if that
    combination already has a row (the same viewer looking at the same
    product again today doesn't inflate the count)."""
    ProductView.objects.get_or_create(
        product=product,
        viewer_key=_viewer_key(request),
        viewed_on=timezone.localdate(),
        defaults={'user': request.user if request.user.is_authenticated else None},
    )
