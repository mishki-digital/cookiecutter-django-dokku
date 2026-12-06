from django.template.response import TemplateResponse


class TranslatableFrontendEditableMixin:
    """
    Fixes for parler + django-CMS FrontendEditableAdminMixin incompatibility.

    1. Parler's TranslatableModelFormMetaclass adds all translated fields as
       class-level attributes on the form, ignoring Meta.fields. This causes
       frontend editing (render_model_block) to fail because the form includes
       required fields that aren't in the POST data.

    2. django-CMS's edit_field only closes the modal after save for CMSPlugin
       models. For regular models the modal stays open. This mixin returns the
       close_frame template after a successful save.

    Use this mixin BEFORE FrontendEditableAdminMixin + TranslatableAdmin:

        class MyAdmin(TranslatableFrontendEditableMixin,
                      FrontendEditableAdminMixin, TranslatableAdmin):
            ...
    """

    def get_form(self, request, obj=None, **kwargs):
        form_class = super().get_form(request, obj, **kwargs)
        requested_fields = kwargs.get("fields")
        if requested_fields:
            for field_name in list(form_class.base_fields):
                if field_name not in requested_fields:
                    del form_class.base_fields[field_name]
        return form_class

    def edit_field(self, request, object_id, language):
        response = super().edit_field(request, object_id, language)
        # After a successful POST save, django-CMS only closes the modal for
        # CMSPlugin instances. For regular models we check if the re-rendered
        # form has no errors (i.e. the save succeeded) and return close_frame.
        if request.method == "POST" and not request.POST.get("_cancel"):
            if hasattr(response, "context_data"):
                form = response.context_data.get("adminform")
                if form and not form.form.errors:
                    return TemplateResponse(
                        request, "admin/cms/page/close_frame.html", {}
                    )
        return response
