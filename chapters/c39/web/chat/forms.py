from django import forms


class AskForm(forms.Form):
    question = forms.CharField(
        min_length=3,
        max_length=2_000,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Ask about Pulse Labs"}),
    )
