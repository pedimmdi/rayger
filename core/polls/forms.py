from django import forms
from .models import Poll


class PollCreateForm(forms.ModelForm):
    class Meta:
        model = Poll
        fields = ['question']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for i in range(8):
            self.fields[f'option_{i}'] = forms.CharField(required=False, max_length=255)

    def clean(self):
        cleaned_data = super().clean()
        options = []

        for i in range(8):
            option_text = cleaned_data.get(f'option_{i}')
            if option_text and str(option_text).strip():
                options.append(str(option_text).strip())

        if len(options) < 2:
            raise forms.ValidationError("at least 2 options are required.")

        self.cleaned_options = options
        return cleaned_data
