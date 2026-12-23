{% raw %}import json
import os
import re
import tempfile
from pathlib import Path
from unittest import mock

import requests
from django.conf import settings
from django.core.cache import cache
from django.template import Context, Template, TemplateSyntaxError
from django.test import TestCase, override_settings

from vite import utils

VITE_APPS = {
    "shop": {
        "dev_url": "http://localhost:9100",
        "manifest": "shop/webapp/.vite/manifest.json",
        "entry": "src/main.ts",
        "entries": {
            "main": "src/main.ts",
            "styles": "styles/main.scss",
        },
    },
    "booking": {
        "dev_url": "http://localhost:9200",
        "manifest": "booking/webapp/.vite/manifest.json",
        "entry": "src/main.ts",
    },
}

MANIFEST = {
    "src/main.ts": {
        "file": "main.js",
        "name": "main",
        "src": "src/main.ts",
        "isEntry": True,
        "imports": ["_shared.js"],
        "css": ["main.css"],
    },
    "_shared.js": {"file": "shared.js", "name": "shared", "css": ["shared.css"]},
    # a second bundle that settings do not list: found by its name
    "src/widget.ts": {
        "file": "widget.js",
        "name": "widget",
        "src": "src/widget.ts",
        "isEntry": True,
        "imports": ["_shared.js"],
    },
    "styles/main.scss": {
        "file": "styles.css",
        "name": "styles",
        "src": "styles/main.scss",
        "isEntry": True,
    },
}


def render(tag):
    return Template("{% load vite_tags %}" + tag).render(Context())


def answering(*urls):
    """A stand-in for requests.head: only the given dev servers answer."""

    def head(url, **kwargs):
        if url in urls:
            return mock.Mock(status_code=404)
        raise requests.ConnectionError()

    return head


@override_settings(VITE_APPS=VITE_APPS)
class ViteTestCase(TestCase):
    def setUp(self):
        cache.clear()
        manifests = mock.patch.object(utils, "get_manifest", return_value=MANIFEST)
        manifests.start()
        self.addCleanup(manifests.stop)
        self.addCleanup(cache.clear)


class BuiltAssetsTestCase(ViteTestCase):
    """Without DEBUG the build is used, and no dev server is asked."""

    def test_main_bundle_with_the_css_of_its_imports(self):
        self.assertEqual(
            utils.get_vite_assets("shop"),
            [
                {"type": "css", "url": "/static/shop/webapp/shared.css"},
                {"type": "css", "url": "/static/shop/webapp/main.css"},
                {"type": "js", "url": "/static/shop/webapp/main.js"},
            ],
        )

    def test_bundle_found_by_its_name(self):
        self.assertEqual(
            utils.get_vite_assets("shop", "widget"),
            [
                {"type": "css", "url": "/static/shop/webapp/shared.css"},
                {"type": "js", "url": "/static/shop/webapp/widget.js"},
            ],
        )

    def test_stylesheet_bundle(self):
        self.assertEqual(
            utils.get_vite_assets("shop", "styles"),
            [{"type": "css", "url": "/static/shop/webapp/styles.css"}],
        )

    def test_shared_chunk_is_not_a_bundle(self):
        self.assertEqual(utils.get_vite_assets("shop", "shared"), [])

    def test_unknown_frontend_and_bundle(self):
        self.assertEqual(utils.get_vite_assets("nothing"), [])
        self.assertEqual(utils.get_vite_assets("shop", "nothing"), [])

    def test_no_probe_without_debug(self):
        with mock.patch.object(utils.requests, "head") as head:
            utils.get_vite_assets("shop")
            self.assertFalse(utils.is_vite_dev_running("shop"))
        head.assert_not_called()

    def test_media(self):
        media = utils.get_vite_media("shop")
        self.assertEqual(media._js, ["/static/shop/webapp/main.js"])
        self.assertEqual(
            media._css,
            {
                "all": [
                    "/static/shop/webapp/shared.css",
                    "/static/shop/webapp/main.css",
                ]
            },
        )


@override_settings(DEBUG=True)
class DevServerTestCase(ViteTestCase):
    """With DEBUG each frontend is loaded from its own dev server, if it runs."""

    def test_running_dev_server(self):
        with mock.patch.object(
            utils.requests, "head", answering("http://localhost:9100")
        ):
            self.assertEqual(
                utils.get_vite_assets("shop"),
                [
                    {"type": "js", "url": "http://localhost:9100/@vite/client"},
                    {"type": "js", "url": "http://localhost:9100/src/main.ts"},
                ],
            )
            self.assertEqual(
                utils.get_vite_assets("shop", "styles"),
                [{"type": "js", "url": "http://localhost:9100/styles/main.scss"}],
            )
            self.assertTrue(utils.is_vite_dev_running("shop"))

    def test_each_frontend_has_its_own_dev_server(self):
        with mock.patch.object(
            utils.requests, "head", answering("http://localhost:9200")
        ):
            shop = utils.get_vite_assets("shop")
            booking = utils.get_vite_assets("booking")

        self.assertEqual(shop[-1]["url"], "/static/shop/webapp/main.js")
        self.assertEqual(booking[-1]["url"], "http://localhost:9200/src/main.ts")

    def test_bundle_without_source_path_comes_from_the_build(self):
        with mock.patch.object(
            utils.requests, "head", answering("http://localhost:9100")
        ):
            assets = utils.get_vite_assets("shop", "widget")

        self.assertEqual(assets[-1]["url"], "/static/shop/webapp/widget.js")

    def test_probe_is_cached(self):
        with mock.patch.object(utils.requests, "head") as head:
            head.side_effect = requests.ConnectionError()
            utils.get_vite_assets("shop")
            utils.get_vite_assets("shop", "styles")

        self.assertEqual(head.call_count, 1)


class ViteAssetTagTestCase(ViteTestCase):
    def test_stylesheets_and_scripts_by_default(self):
        html = render("{% vite_asset 'shop' %}")

        self.assertIn('<link rel="stylesheet" href="/static/shop/webapp/main.css">', html)
        self.assertIn(
            '<script type="module" src="/static/shop/webapp/main.js"></script>', html
        )

    def test_only_css(self):
        html = render("{% vite_asset 'shop' only='css' %}")

        self.assertIn("main.css", html)
        self.assertNotIn("<script", html)

    def test_only_js_of_a_named_bundle(self):
        html = render("{% vite_asset 'shop' 'widget' only='js' %}")

        self.assertIn("widget.js", html)
        self.assertNotIn("<link", html)

    def test_unknown_only_value_fails_loudly(self):
        with self.assertRaises(TemplateSyntaxError):
            render("{% vite_asset 'shop' only='styles' %}")

    def test_unknown_frontend_renders_nothing(self):
        self.assertEqual(render("{% vite_asset 'nothing' %}"), "")

    def test_is_dev(self):
        self.assertEqual(render("{% vite_is_dev 'shop' %}"), "False")

    def test_url_of_a_bundle(self):
        self.assertEqual(
            render("{% vite_asset_url 'shop' 'styles' %}"),
            "/static/shop/webapp/styles.css",
        )
        self.assertEqual(render("{% vite_asset_url 'shop' 'nothing' %}"), "")

    @override_settings(DEBUG=True)
    def test_url_of_a_bundle_on_the_dev_server(self):
        with mock.patch.object(
            utils.requests, "head", answering("http://localhost:9100")
        ):
            self.assertEqual(
                render("{% vite_asset_url 'shop' 'styles' %}"),
                "http://localhost:9100/styles/main.scss",
            )


class ManifestTestCase(TestCase):
    def test_project_frontend_is_built(self):
        """The 'default' frontend resolves from the build in web/static/dist."""
        urls = [asset["url"] for asset in utils.get_vite_assets("default")]

        self.assertIn("/static/dist/main.css", urls)
        self.assertIn("/static/dist/main.js", urls)
        self.assertEqual(
            utils.get_vite_url("default", "print"), "/static/dist/print.css"
        )

    def test_editor_stylesheet_is_built(self):
        """The stylesheet the text editor is pointed at exists."""
        url = settings.CKEDITOR_SETTINGS["contentsCss"]

        self.assertTrue(url.startswith(settings.STATIC_URL))
        self.assertIsNotNone(utils.finders.find(url[len(settings.STATIC_URL) :]))
        self.assertEqual(utils.get_vite_url("default", "ckeditor"), url)

    def test_editor_styles_are_in_site_and_editor(self):
        """What an editor can choose looks the same in the editor and on the site."""
        for name in ("ckeditor.css", "main.css"):
            css = Path(utils.finders.find(f"dist/{name}")).read_text(encoding="utf-8")

            for style in settings.CKEDITOR_SETTINGS["stylesSet"]:
                for css_class in style["attributes"]["class"].split():
                    self.assertRegex(css, rf"\.{css_class}(?![\w-])", name)

            # A custom property without a value silently disables its rule.
            used = set(re.findall(r"var\((--[\w-]+)\)", css))
            defined = set(re.findall(r"[{;](--[\w-]+):", css))
            self.assertEqual(used - defined, set(), name)

    @override_settings(DEBUG=True, VITE_APPS=VITE_APPS)
    def test_rebuilt_manifest_is_read_again_with_debug(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "manifest.json"
            path.write_text(json.dumps({"src/main.ts": {"file": "one.js"}}))

            with mock.patch.object(utils.finders, "find", return_value=str(path)):
                self.assertEqual(
                    utils.get_manifest("shop")["src/main.ts"]["file"], "one.js"
                )

                path.write_text(json.dumps({"src/main.ts": {"file": "two.js"}}))
                later = path.stat().st_mtime + 10
                os.utime(path, (later, later))

                self.assertEqual(
                    utils.get_manifest("shop")["src/main.ts"]["file"], "two.js"
                )
{% endraw %}
