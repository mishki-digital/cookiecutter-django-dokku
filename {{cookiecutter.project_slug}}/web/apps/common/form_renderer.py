from django.forms.renderers import DjangoTemplates


class CustomFormRenderer(DjangoTemplates):
    field_template_name = 'common/forms/field.html'
    # form_template_name = 'common/forms/div.html'
