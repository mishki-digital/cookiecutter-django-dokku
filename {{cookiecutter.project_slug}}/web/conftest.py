import pytest
from django.contrib.sites.models import Site


@pytest.fixture(autouse=True)
def ensure_default_site(db):
    """Ensure the default site (SITE_ID=1) exists for CMS tests."""
    Site.objects.get_or_create(
        id=1,
        defaults={"domain": "testserver", "name": "Test Server"},
    )


@pytest.fixture(autouse=True)
def clear_cache():
    """Clear Django's cache after every test.

    The CMS caches rendered placeholders and menus; without this the HTML
    of one test can show up in the next.
    """
    yield
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def redaktor_user(db):
    """A staff user in the Redaktor group (settings/sections/permissions.py).

    For a superuser use pytest-django's own ``admin_user`` fixture.
    """
    from django.conf import settings
    from django.contrib.auth.models import Group, User

    from common.permissions import sync_redaktor_group

    sync_redaktor_group()
    user = User.objects.create_user(
        username="redaktor",
        email="redaktor@example.com",
        password="redaktor123",
        is_staff=True,
    )
    user.groups.add(Group.objects.get(name=settings.REDAKTOR_GROUP_NAME))
    return user
