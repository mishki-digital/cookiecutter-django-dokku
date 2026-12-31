from django.db import Error, connection
from django.http import HttpResponse
from django.urls import get_resolver


class HealthCheckMiddleware:
    """Answers /health/ with 200 when Django and the database work.

    Dokku asks before it switches to a new release (``app.json``), and calls
    the container by its ip. It is therefore a middleware before all others and
    not a view: they would refuse a host that is not in ``ALLOWED_HOSTS``.
    """

    path = "/health/"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == self.path:
            return self.check()
        return self.get_response(request)

    def check(self):
        # An error in urls.py, or in anything it imports, breaks every page.
        # Django only finds it with the first request, so load it here.
        get_resolver().url_patterns
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Error:
            # No details: everyone can open this address.
            return self.answer("database not available", 503)
        return self.answer("ok", 200)

    def answer(self, text, status):
        return HttpResponse(
            text,
            status=status,
            content_type="text/plain",
            headers={"Cache-Control": "no-store"},
        )
