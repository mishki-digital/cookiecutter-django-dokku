"""
The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/1.11/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  url(r'^$', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  url(r'^$', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.conf.urls import url, include
    2. Add a URL to urlpatterns:  url(r'^blog/', include('blog.urls'))
"""
from cms.sitemaps import CMSSitemap
from django.contrib.sitemaps.views import sitemap
from django.contrib import admin
from django.urls import path, re_path
from django.conf.urls import include
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from django.views.i18n import JavaScriptCatalog

admin.autodiscover()
admin.site.enable_nav_sidebar = False
admin.site.site_header = "{{ cookiecutter.project_name }}"


sitemaps = {
    "cmspages": CMSSitemap,
}

urlpatterns = i18n_patterns(
    re_path('jsi18n/', JavaScriptCatalog.as_view(), name='javascript-catalog'),
)

urlpatterns += [

    path("robots.txt", include("robots.urls")),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}),
]

urlpatterns += i18n_patterns(
    # the editor guide, staff only (DOCS_ACCESS); before admin/ so that the
    # admin's catch-all does not take it
    path("admin/docs/", include("docs.urls")),
    path("admin/", admin.site.urls),
    path("common/", include("common.urls")),
    # the library of plugin presets, linked in the CMS toolbar
    path("plugin-presets/", include("plugin_presets.urls")),
    path("", include("cms.urls")),
)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    import debug_toolbar
    urlpatterns += [re_path(r"^__debug__/", include(debug_toolbar.urls))]