# vite/apps.py
from django.apps import AppConfig
from django.conf import settings


class ViteConfig(AppConfig):
    name = "vite"

    # The Vite manifest of every frontend registered in settings.VITE_APPS,
    # by its key. Read once at startup; see vite.utils.get_manifest.
    manifests = {}

    def ready(self):
        from vite.utils import load_manifest

        for app_name in getattr(settings, "VITE_APPS", {}):
            load_manifest(app_name)
