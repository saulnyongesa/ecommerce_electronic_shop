import threading
import time
from datetime import datetime, timezone as dt_timezone

from django.core.cache import cache
from django.db import close_old_connections

CACHE_KEY = 'dashboard_live_stats'
POLL_INTERVAL_SECONDS = 5

_thread_started = False
_thread_lock = threading.Lock()


def compute_stats():
    from apps.orders.models import Order
    from apps.products.models import Category, Product

    return {
        'product_count': Product.objects.count(),
        'category_count': Category.objects.count(),
        'order_count': Order.objects.count(),
        'pending_order_count': Order.objects.filter(status__in=['pending', 'processing']).count(),
        'updated_at': datetime.now(dt_timezone.utc).isoformat(),
    }


def refresh_cached_stats():
    stats = compute_stats()
    cache.set(CACHE_KEY, stats, timeout=None)
    return stats


def get_cached_stats():
    return cache.get(CACHE_KEY)


def _poll_loop():
    while True:
        try:
            refresh_cached_stats()
        except Exception:
            # A single bad cycle (e.g. DB briefly unavailable) must not kill
            # the background thread -- it just tries again next interval.
            pass
        finally:
            close_old_connections()
        time.sleep(POLL_INTERVAL_SECONDS)


def start_background_thread():
    """Starts one daemon thread per process that periodically refreshes
    the live-stats cache entry.

    Production caveat: each gunicorn worker process gets its OWN thread
    and its OWN in-memory cache (Django's default LocMemCache is
    per-process, not shared) -- so with multiple workers, "live" stats
    can differ slightly between requests depending on which worker
    handles them, and every worker redundantly re-runs the same queries.
    A correct multi-process/multi-dyno version needs a shared cache
    backend (e.g. Redis) and a single scheduled task (e.g. Celery beat),
    not per-process threads. This is a deliberate, disclosed scope cut --
    the pattern is real and demonstrated correctly, but it does not
    scale past one process as written.
    """
    global _thread_started
    with _thread_lock:
        if _thread_started:
            return
        _thread_started = True
        thread = threading.Thread(target=_poll_loop, daemon=True, name='dashboard-live-stats')
        thread.start()
