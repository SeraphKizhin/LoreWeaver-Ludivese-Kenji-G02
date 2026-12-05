from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, Feedback


class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email', 'role')

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'contact_number', 'profile_photo')

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['category', 'subject', 'message']
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'Short summary of your feedback or suggestion'}),
            'message': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Share details, ideas, or issues you encountered...'}),
        }

    def clean_subject(self):
        subject = self.cleaned_data.get('subject', '').strip()
        if len(subject) < 3:
            raise forms.ValidationError("Subject must be at least 3 characters.")
        return subject

    def clean_message(self):
        msg = self.cleaned_data.get('message', '').strip()
        if len(msg) < 5:
            raise forms.ValidationError("Message must be at least 5 characters.")
        return msg