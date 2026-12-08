import base64
from io import BytesIO
from PIL import Image
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, Feedback


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email Address")

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email')

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = 'creator'
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    email = forms.EmailField(required=True, label="Email Address")
    photo_file = forms.ImageField(
        required=False,
        label="Profile Picture (Optional)",
        help_text="PNG, JPG, or WEBP (max 5MB)."
    )
    remove_photo = forms.BooleanField(
        required=False,
        label="Remove current profile picture"
    )

    class Meta:
        model = CustomUser
        fields = ('username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not (self.instance and self.instance.pk and self.instance.profile_photo_data):
            self.fields.pop('remove_photo', None)

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        qs = CustomUser.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Another account is already using this email address.")
        return email

    def clean_photo_file(self):
        image = self.cleaned_data.get('photo_file')
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Profile picture must be 5MB or smaller.")
        return image

    def save(self, commit=True):
        user = super().save(commit=False)
        photo_file = self.cleaned_data.get('photo_file')

        if self.cleaned_data.get('remove_photo'):
            user.profile_photo_data = None
            user.profile_photo = None

        if photo_file:
            img = Image.open(photo_file)
            img.thumbnail((300, 300))
            buffer = BytesIO()
            if img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGBA')
                img.save(buffer, format='PNG', optimize=True)
                mime = 'image/png'
            else:
                img = img.convert('RGB')
                img.save(buffer, format='JPEG', quality=85, optimize=True)
                mime = 'image/jpeg'
            encoded = base64.b64encode(buffer.getvalue()).decode('utf-8')
            user.profile_photo_data = f"data:{mime};base64,{encoded}"
            user.profile_photo = None

        if commit:
            user.save()
        return user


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