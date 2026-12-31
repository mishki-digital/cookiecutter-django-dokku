from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.db import OperationalError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.sites.models import Site

from cms.api import create_page, add_plugin
from cms.models import Page, PageContent


class DjangoSetupTestCase(TestCase):
    def setUp(self):
        # Create a team user
        self.user = User.objects.create_user(username="testuser", password="12345")

    def test_django_setup(self):
        # Test if Django is set up correctly
        self.assertTrue(True)

    def test_admin_login(self):
        # Test if we can access the admin login page
        response = self.client.get(reverse("admin:login"))
        self.assertEqual(response.status_code, 200)

    def test_user_creation(self):
        # Test if we can create and retrieve a user
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(User.objects.first().username, "testuser")

    def test_database_connection(self):
        # Test if we can perform a simple database query
        users = User.objects.all()
        self.assertIsNotNone(users)


class HealthCheckTestCase(TestCase):
    """/health/ is asked by Dokku during a deploy, see app.json."""

    def test_ok(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")

    @override_settings(ALLOWED_HOSTS=["example.com"])
    def test_any_host(self):
        # Dokku calls the container by its ip
        response = self.client.get("/health/", headers={"host": "172.17.0.5:5000"})
        self.assertEqual(response.status_code, 200)

    def test_database_down(self):
        with patch("common.middleware.connection.cursor", side_effect=OperationalError("secret")):
            response = self.client.get("/health/")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"secret", response.content)

    @override_settings(ROOT_URLCONF="does_not_exist")
    def test_broken_urls(self):
        # Without urls Django cannot even show its error page
        with self.assertRaises(ModuleNotFoundError):
            self.client.get("/health/")


class CMSPageTestCase(TestCase):
    """Test Django CMS page creation and retrieval."""

    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.get_or_create(
            id=1,
            defaults={"domain": "testserver", "name": "Test Server"},
        )[0]
        cls.superuser = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="adminpass123",
        )

    def test_create_cms_page(self):
        """Test that a CMS page can be created via the API."""
        page = create_page(
            title="Test Home Page",
            template="cms/standard_with_title.html",
            language="en",
            created_by=self.superuser,
        )
        self.assertIsNotNone(page)
        self.assertIsInstance(page, Page)
        self.assertEqual(Page.objects.count(), 1)

    def test_page_has_content(self):
        """Test that a created page has a PageContent record."""
        page = create_page(
            title="Content Test Page",
            template="cms/standard_with_title.html",
            language="en",
            created_by=self.superuser,
        )
        page_content = PageContent.objects.filter(page=page, language="en")
        self.assertEqual(page_content.count(), 1)
        self.assertEqual(page_content.first().title, "Content Test Page")

    def test_page_with_text_plugin(self):
        """Test that a text plugin can be added to a CMS page placeholder."""
        page = create_page(
            title="Plugin Test Page",
            template="cms/standard_with_title.html",
            language="en",
            created_by=self.superuser,
        )
        page_content = PageContent.objects.get(page=page, language="en")
        placeholder = page_content.get_placeholders().get(slot="content")

        plugin = add_plugin(
            placeholder,
            "TextPlugin",
            "en",
            body="<p>Hello from CI tests!</p>",
        )
        self.assertIsNotNone(plugin)
        self.assertEqual(plugin.body, "<p>Hello from CI tests!</p>")

    def test_superuser_can_access_admin(self):
        """Test that the superuser can log into the Django admin."""
        self.client.login(username="admin", password="adminpass123")
        response = self.client.get("/en/admin/")
        self.assertEqual(response.status_code, 200)

    def test_cms_page_admin_accessible(self):
        """Test that CMS page admin is accessible."""
        self.client.login(username="admin", password="adminpass123")
        # django CMS 5 lists pages under pagecontent; cms/page/ redirects there
        response = self.client.get("/en/admin/cms/pagecontent/")
        self.assertEqual(response.status_code, 200)


class MiltonPluginTestCase(TestCase):
    """Test that the milton package's plugins work on a page of this project."""

    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.get_or_create(
            id=1,
            defaults={"domain": "testserver", "name": "Test Server"},
        )[0]
        cls.superuser = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="adminpass123",
        )

    def test_page_with_row_and_column_renders(self):
        """Test that a page with a milton row renders with milton's stylesheet."""
        page = create_page(
            title="Layout Test Page",
            template="cms/standard_with_title.html",
            language="en",
            created_by=self.superuser,
        )
        page_content = PageContent.objects.get(page=page, language="en")
        placeholder = page_content.get_placeholders().get(slot="content")

        row = add_plugin(placeholder, "RowPlugin", "en", columns=2)
        column = add_plugin(placeholder, "ColumnPlugin", "en", target=row)
        add_plugin(
            placeholder,
            "TextPlugin",
            "en",
            target=column,
            body="<p>Hello from a column!</p>",
        )

        response = self.client.get(page.get_absolute_url("en"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("row-columns-2", html)
        self.assertIn("Hello from a column!", html)
        # Milton adds its own stylesheet through the sekizai block "css"
        self.assertIn("milton/milton.css", html)


def test_redaktor_saves_and_inserts_a_preset(client, admin_user, redaktor_user):
    """An editor turns a row into a preset and inserts it again (plugin-presets)."""
    from cms.utils.urlutils import add_url_parameters, admin_reverse
    from plugin_presets.models import PluginPreset

    page = create_page(
        title="Preset Test Page",
        template="cms/standard_with_title.html",
        language="en",
        created_by=admin_user,
    )
    page_content = PageContent.objects.get(page=page, language="en")
    placeholder = page_content.get_placeholders().get(slot="content")
    row = add_plugin(placeholder, "RowPlugin", "en", columns=2)
    add_plugin(placeholder, "ColumnPlugin", "en", target=row)
    client.force_login(redaktor_user)

    url = admin_reverse("plugin_presets_pluginpreset_create_from_content")
    url = add_url_parameters(url, language="en", plugin=row.pk)
    client.post(url, {"name": "Two columns", "new_category": "Layout"})
    preset = PluginPreset.objects.get(name="Two columns")

    url = add_url_parameters(
        admin_reverse("cms_placeholder_add_plugin"),
        placeholder_id=placeholder.pk,
        plugin_type="PresetInsertPlugin",
        plugin_language="en",
        plugin_position=3,
    )
    client.post(url, {"preset": preset.pk})
    plugins = placeholder.get_plugins("en").order_by("position")
    assert [plugin.plugin_type for plugin in plugins] == ["RowPlugin", "ColumnPlugin"] * 2

    # The library and the category page fit into this project's base.html
    assert "Two columns" in client.get(reverse("plugin_presets:library")).content.decode()
    response = client.get(preset.category.get_absolute_url())
    assert "Two columns" in response.content.decode()


class RedaktorGroupTestCase(TestCase):
    """Test the Redaktor group of settings/sections/permissions.py."""

    def test_configured_apps_and_models_exist(self):
        """A typo in REDAKTOR_PERMISSIONS would silently grant nothing."""
        for app_label, models in settings.REDAKTOR_PERMISSIONS.items():
            known = set(
                ContentType.objects.filter(app_label=app_label).values_list(
                    "model", flat=True
                )
            )
            self.assertTrue(known, f"no models in app '{app_label}'")
            if models != "__all__":
                self.assertEqual(set(models) - known, set(), app_label)

    def test_group_gets_model_and_extra_permissions(self):
        from common.permissions import sync_redaktor_group

        sync_redaktor_group()
        group = Group.objects.get(name=settings.REDAKTOR_GROUP_NAME)
        granted = {
            f"{app_label}.{codename}"
            for app_label, codename in group.permissions.values_list(
                "content_type__app_label", "codename"
            )
        }
        self.assertIn("cms.change_cmsplugin", granted)
        self.assertIn("milton.change_pagecontentmodel", granted)
        for permission in settings.REDAKTOR_EXTRA_PERMISSIONS:
            self.assertIn(permission, granted)
        # A second run changes nothing: extra permissions are not removed again
        stats = sync_redaktor_group()
        self.assertEqual((stats["added"], stats["removed"]), (0, 0))


class ErrorPageTestCase(TestCase):
    def test_unknown_url_renders_the_404_page(self):
        response = self.client.get("/en/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertIn("find that page", response.content.decode())


def test_redaktor_user_can_open_the_admin(client, redaktor_user):
    client.force_login(redaktor_user)
    response = client.get("/en/admin/")
    assert response.status_code == 200


def test_docs_are_served_to_staff_only(client, admin_user, django_user_model, tmp_path, monkeypatch):
    """The built editor guide is served at /admin/docs/, to staff only."""
    import docs.views

    (tmp_path / "index.html").write_text("<h1>Editor guide</h1>", encoding="utf-8")
    monkeypatch.setattr(docs.views, "DOCS_ROOT", str(tmp_path))

    # anonymous visitors and users without staff status get the login page
    response = client.get("/en/admin/docs/index.html")
    assert b"Editor guide" not in response.content

    client.force_login(django_user_model.objects.create_user("visitor", password="x"))
    response = client.get("/en/admin/docs/index.html")
    assert b"Editor guide" not in response.content

    client.force_login(admin_user)
    response = client.get("/en/admin/docs/")
    assert response.status_code == 301
    assert response["Location"].endswith("/admin/docs/index.html")
    response = client.get("/en/admin/docs/index.html")
    assert response.status_code == 200
    assert b"Editor guide" in b"".join(response.streaming_content)
