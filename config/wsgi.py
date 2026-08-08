import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

application = get_wsgi_application()

# Started here rather than in AppConfig.ready(): ready() also fires for
# every management command (migrate, test, shell, ...) and, under
# runserver's autoreloader, in the watcher process too -- neither should
# spin up a polling thread. wsgi.py is only imported by an actual serving
# process (runserver's child process, or a gunicorn worker), so this is
# the correct one-thread-per-real-process hook point.
from apps.dashboard.live_stats import start_background_thread  # noqa: E402

start_background_thread()
