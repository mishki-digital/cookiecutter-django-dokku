from django.shortcuts import render
from django import forms


class KitchenForm(forms.Form):
    text_input = forms.CharField(max_length=200, help_text="Text input field")
    date = forms.DateInput()
    select_input = forms.ChoiceField(
        choices=[
            ("option1", "Option 1"),
            ("option2", "Option 2"),
        ]
    )


def kitchen_sink(request):

    context = {
        "form": KitchenForm(),
    }

    return render(request, "common/kitchen-sink.html", context)
