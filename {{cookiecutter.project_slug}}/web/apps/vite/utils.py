# vite/utils.py
"""Resolve the bundles of the project's Vite frontends to URLs.

Every frontend is registered in ``settings.VITE_APPS`` (see
``settings/sections/vite.py``) with its own dev server URL and manifest.

With ``DEBUG`` on and the frontend's dev server answering, a bundle is loaded
from that server, which gives hot module reloading. In every other case
(production, tests, dev server stopped) the built files are used, looked up in
the frontend's Vite manifest.
"""
import json
import logging
from pathlib import Path, PurePosixPath

import requests
from django import forms
from django.apps import apps
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.templatetags.static import static

logger = logging.getLogger(__name__)

# How long the answer of a dev server probe is reused, and how long a probe
# may take. Both in seconds.
PROBE_TTL = 5
PROBE_TIMEOUT = 0.1

# Modification time of each manifest as it was last read, so that DEBUG reads
# a manifest again only after a build changed it.
_manifest_mtimes = {}

# Problems already logged, so a broken tag does not log on every request.
_warned = set()


def _warn_once(message, *args):
    key = (message, args)
    if key not in _warned:
        _warned.add(key)
        logger.warning(message, *args)


def get_config(app_name):
    """The ``VITE_APPS`` entry of a frontend, or ``None``."""
    return getattr(settings, "VITE_APPS", {}).get(app_name)


def _manifest_file(app_name):
    config = get_config(app_name)
    if not config or not config.get("manifest"):
        return None
    return finders.find(config["manifest"])


def load_manifest(app_name):
    """Read a frontend's manifest from disk into ``ViteConfig.manifests``."""
    manifests = apps.get_app_config("vite").manifests
    path = _manifest_file(app_name)
    manifest, mtime = {}, None

    if path:
        try:
            mtime = Path(path).stat().st_mtime
            with open(path, encoding="utf-8") as file:
                manifest = json.load(file)
        except (OSError, ValueError) as error:
            logger.error("Vite manifest of '%s' could not be read: %s", app_name, error)
            manifest, mtime = {}, None
    else:
        config = get_config(app_name) or {}
        logger.warning(
            "Vite manifest of '%s' not found (%s). Build that frontend.",
            app_name,
            config.get("manifest"),
        )

    manifests[app_name] = manifest
    _manifest_mtimes[app_name] = mtime
    return manifest


def get_manifest(app_name):
    """
    The manifest of a frontend.

    Manifests are read once at startup. With ``DEBUG`` on, a manifest is read
    again whenever the file changed, so a rebuild is picked up without
    restarting the Django dev server.
    """
    manifests = apps.get_app_config("vite").manifests

    if settings.DEBUG:
        path = _manifest_file(app_name)
        if path:
            try:
                mtime = Path(path).stat().st_mtime
            except OSError:
                mtime = None
            if mtime != _manifest_mtimes.get(app_name):
                load_manifest(app_name)

    return manifests.get(app_name, {})


def is_vite_dev_running(app_name, dev_url=None, timeout=PROBE_TIMEOUT):
    """
    Whether the dev server of a frontend answers. Always ``False`` without
    ``DEBUG``, so a production server never probes anything. The answer is
    cached per frontend for a few seconds.
    """
    if not settings.DEBUG:
        return False

    if dev_url is None:
        dev_url = (get_config(app_name) or {}).get("dev_url")
    if not dev_url:
        return False

    cache_key = f"vite_dev_{app_name}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        response = requests.head(dev_url, timeout=timeout)
        is_running = response.status_code < 500
    except requests.RequestException:
        is_running = False

    cache.set(cache_key, is_running, timeout=PROBE_TTL)
    return is_running


def _entry_path(config, bundle_name):
    """Source path of a bundle, as the dev server and the manifest know it."""
    path = config.get("entries", {}).get(bundle_name)
    if path is None and bundle_name == "main":
        path = config.get("entry")
    return path


def _find_manifest_entry(manifest, bundle_name, entry_path=None):
    """A bundle's manifest entry, by its source path or else by its name."""
    if entry_path and entry_path in manifest:
        return manifest[entry_path]
    for entry in manifest.values():
        if entry.get("isEntry") and entry.get("name") == bundle_name:
            return entry
    return None


def _collect_css(manifest, entry, visited=None):
    """CSS files of an entry and of everything it imports, imports first."""
    if visited is None:
        visited = set()

    css_files = []
    for import_key in entry.get("imports", []):
        if import_key in visited:
            continue
        visited.add(import_key)
        imported = manifest.get(import_key)
        if imported:
            css_files.extend(_collect_css(manifest, imported, visited))

    css_files.extend(entry.get("css", []))
    return css_files


def _built_url(config, file):
    """URL of a built file. It lies next to the manifest's ``.vite`` folder."""
    folder = PurePosixPath(config["manifest"]).parent
    if folder.name == ".vite":
        folder = folder.parent
    return static((folder / file).as_posix())


def get_vite_assets(app_name, bundle_name="main"):
    """
    The assets of one bundle of a frontend.

    Args:
        app_name: Key in ``VITE_APPS`` (e.g. 'default', 'dashboard')
        bundle_name: Name of the entry point (e.g. 'main', 'print')

    Returns:
        list[dict]: dicts with 'type' ('js' or 'css') and 'url', stylesheets first
    """
    config = get_config(app_name)
    if not config:
        _warn_once("Vite frontend '%s' is not registered in VITE_APPS.", app_name)
        return []

    entry_path = _entry_path(config, bundle_name)
    dev_url = (config.get("dev_url") or "").rstrip("/")

    # DEV SERVER - it injects the CSS through the script, so there are no
    # stylesheets to link. A bundle without a known source path cannot be
    # asked from the dev server and falls through to the build.
    if entry_path and is_vite_dev_running(app_name, dev_url):
        assets = []
        if bundle_name == "main":
            assets.append({"type": "js", "url": f"{dev_url}/@vite/client"})
        assets.append({"type": "js", "url": f"{dev_url}/{entry_path}"})
        return assets

    # BUILD - look the bundle up in the manifest
    manifest = get_manifest(app_name)
    entry = _find_manifest_entry(manifest, bundle_name, entry_path)
    if not entry:
        _warn_once(
            "Vite bundle '%s' of '%s' is not in the manifest. "
            "Check its name and build that frontend.",
            bundle_name,
            app_name,
        )
        return []

    assets = []
    seen = set()
    for css in _collect_css(manifest, entry):
        if css not in seen:
            seen.add(css)
            assets.append({"type": "css", "url": _built_url(config, css)})

    entry_file = entry["file"]
    if entry_file.endswith(".css"):
        if entry_file not in seen:
            assets.append({"type": "css", "url": _built_url(config, entry_file)})
    else:
        assets.append({"type": "js", "url": _built_url(config, entry_file)})

    return assets


def get_vite_url(app_name, bundle_name="main"):
    """
    URL of the one file a bundle is built into.

    For a bundle that needs a tag of its own, such as a stylesheet with a
    media attribute: ``<link rel="stylesheet" href="..." media="print">``.
    With the dev server running this is the bundle's source on that server,
    which answers a stylesheet link with the compiled CSS.

    Returns:
        str: the URL, or "" if the frontend or the bundle is unknown
    """
    config = get_config(app_name)
    if not config:
        _warn_once("Vite frontend '%s' is not registered in VITE_APPS.", app_name)
        return ""

    entry_path = _entry_path(config, bundle_name)
    dev_url = (config.get("dev_url") or "").rstrip("/")

    if entry_path and is_vite_dev_running(app_name, dev_url):
        return f"{dev_url}/{entry_path}"

    entry = _find_manifest_entry(get_manifest(app_name), bundle_name, entry_path)
    if not entry:
        _warn_once(
            "Vite bundle '%s' of '%s' is not in the manifest. "
            "Check its name and build that frontend.",
            bundle_name,
            app_name,
        )
        return ""

    return _built_url(config, entry["file"])


def get_vite_media(app_name, bundle_name="main"):
    """
    A Django forms.Media object for a bundle of a frontend.

    Uses the dev server when it runs and the build otherwise. Useful for
    admin forms, CMS toolbars and anything else that works with forms.Media.

    Example:
        from vite.utils import get_vite_media

        class MyToolbar(CMSToolbar):
            @property
            def media(self):
                return get_vite_media('dashboard')

        class MyAdminForm(forms.ModelForm):
            @property
            def media(self):
                return super().media + get_vite_media('dashboard', 'editor')
    """
    assets = get_vite_assets(app_name, bundle_name)

    js_urls = [asset["url"] for asset in assets if asset["type"] == "js"]
    css_urls = [asset["url"] for asset in assets if asset["type"] == "css"]

    return forms.Media(
        js=tuple(js_urls),
        css={"all": tuple(css_urls)} if css_urls else {},
    )
