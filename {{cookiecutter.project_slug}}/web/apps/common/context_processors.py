# myapp/context_processors.py
from django.conf import settings


def debug_mode(request):
    return {"DEBUG": settings.DEBUG}


def cms_edit_mode(request):
    if request.toolbar and request.toolbar.edit_mode_active:
        return {"EDIT_MODE": True}
    return {"EDIT_MODE": False}
