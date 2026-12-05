import base64
from io import BytesIO
from PIL import Image
from django import forms
from .models import Universe, Character, Location, Faction, Monster, Item


class UniverseForm(forms.ModelForm):
    class Meta:
        model = Universe
        fields = ['name', 'description']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 2:
            raise forms.ValidationError("Universe name must be at least 2 non-space characters.")

        if self.user:
            qs = Universe.objects.filter(creator=self.user, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("You already have a Universe with this name.")
        return name


class BaseLoreEntityForm(forms.ModelForm):
    image_file = forms.ImageField(
        required=False,
        label="Image (Optional)",
        help_text="PNG, JPG, or WEBP (max 5MB). Automatically resized for fast loading."
    )
    remove_image = forms.BooleanField(
        required=False,
        label="Remove current image"
    )

    def __init__(self, *args, **kwargs):
        self.universe = kwargs.pop('universe', None)
        super().__init__(*args, **kwargs)
        if not (self.instance and self.instance.pk and self.instance.image_data):
            self.fields.pop('remove_image', None)

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        label = self._meta.model._meta.verbose_name.title()
        if len(name) < 2:
            raise forms.ValidationError(f"{label} name must be at least 2 non-space characters.")

        if self.universe:
            qs = self._meta.model.objects.filter(universe=self.universe, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError(f"A {label} with this name already exists in this Universe.")
        return name

    def clean_image_file(self):
        image = self.cleaned_data.get('image_file')
        if image:
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Image file must be 5MB or smaller.")
        return image

    def save(self, commit=True):
        instance = super().save(commit=False)
        image_file = self.cleaned_data.get('image_file')

        if self.cleaned_data.get('remove_image'):
            instance.image_data = None

        if image_file:
            img = Image.open(image_file)
            img.thumbnail((600, 600))
            buffer = BytesIO()
            if img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGBA')
                img.save(buffer, format='PNG', optimize=True)
                mime = 'image/png'
            else:
                img = img.convert('RGB')
                img.save(buffer, format='JPEG', quality=82, optimize=True)
                mime = 'image/jpeg'
            encoded = base64.b64encode(buffer.getvalue()).decode('utf-8')
            instance.image_data = f"data:{mime};base64,{encoded}"

        if commit:
            instance.save()
        return instance


class CharacterForm(BaseLoreEntityForm):
    class Meta:
        model = Character
        fields = ['name', 'aliases', 'role', 'description']


class LocationForm(BaseLoreEntityForm):
    class Meta:
        model = Location
        fields = ['name', 'region', 'climate', 'description']


class FactionForm(BaseLoreEntityForm):
    class Meta:
        model = Faction
        fields = ['name', 'alignment', 'leader', 'description']


class MonsterForm(BaseLoreEntityForm):
    class Meta:
        model = Monster
        fields = ['name', 'species', 'threat_level', 'habitat', 'description']


class ItemForm(BaseLoreEntityForm):
    class Meta:
        model = Item
        fields = ['name', 'item_type', 'rarity', 'description']