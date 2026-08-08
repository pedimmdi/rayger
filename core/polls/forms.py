from django import forms
from django.utils import timezone
from .models import Poll, Category


class PollCreateForm(forms.ModelForm):
    expires_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        input_formats=['%Y-%m-%dT%H:%M'],
    )

    class Meta:
        model = Poll
        fields = ['question', 'category', 'allow_multiple', 'is_private', 'expires_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].required = False
        self.fields['category'].queryset = Category.objects.all()
        self.fields['is_private'].label = "Private poll (only people with the link can see it)"
        for i in range(8):
            self.fields[f'option_{i}'] = forms.CharField(required=False, max_length=255)

    def clean_expires_at(self):
        expires_at = self.cleaned_data.get('expires_at')
        if expires_at and expires_at <= timezone.now():
            raise forms.ValidationError("Expiration date must be in the future.")
        return expires_at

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


class PollEditForm(PollCreateForm):
    pass


class CommentForm(forms.Form):
    text = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={'placeholder': 'Write a comment...'}),
        required=True
    )

    def clean_text(self):
        text = self.cleaned_data.get('text', '').strip()
        if not text:
            raise forms.ValidationError("Comment cannot be empty.")
        return text
