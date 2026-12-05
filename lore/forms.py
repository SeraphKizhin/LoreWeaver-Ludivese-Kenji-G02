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
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Image file must be 5MB or smaller.")
        return image

    def _save_reverse_m2m(self, instance):
        pass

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

        old_save_m2m = self.save_m2m

        def custom_save_m2m():
            old_save_m2m()
            self._save_reverse_m2m(instance)

        self.save_m2m = custom_save_m2m

        if commit:
            instance.save()
            self.save_m2m()
        return instance


class CharacterForm(BaseLoreEntityForm):
    class Meta:
        model = Character
        fields = ['name', 'aliases', 'role', 'description', 'factions', 'items']
        widgets = {
            'factions': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'items': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.universe:
            self.fields['factions'].queryset = Faction.objects.filter(universe=self.universe).order_by('name')
            self.fields['items'].queryset = Item.objects.filter(universe=self.universe).order_by('name')


class LocationForm(BaseLoreEntityForm):
    monsters = forms.ModelMultipleChoiceField(
        queryset=Monster.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        label="Monsters"
    )

    class Meta:
        model = Location
        fields = ['name', 'region', 'climate', 'description', 'factions', 'items']
        widgets = {
            'factions': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'items': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.universe:
            self.fields['factions'].queryset = Faction.objects.filter(universe=self.universe).order_by('name')
            self.fields['monsters'].queryset = Monster.objects.filter(universe=self.universe).order_by('name')
            self.fields['items'].queryset = Item.objects.filter(universe=self.universe).order_by('name')
        if self.instance and self.instance.pk:
            self.fields['monsters'].initial = self.instance.monsters.all()

    def _save_reverse_m2m(self, instance):
        instance.monsters.set(self.cleaned_data.get('monsters', []))


class FactionForm(BaseLoreEntityForm):
    locations = forms.ModelMultipleChoiceField(
        queryset=Location.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        label="Locations"
    )
    characters = forms.ModelMultipleChoiceField(
        queryset=Character.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        label="Characters"
    )
    monsters = forms.ModelMultipleChoiceField(
        queryset=Monster.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        label="Monsters"
    )

    class Meta:
        model = Faction
        fields = ['name', 'alignment', 'leader', 'description', 'items']
        widgets = {
            'items': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.universe:
            self.fields['locations'].queryset = Location.objects.filter(universe=self.universe).order_by('name')
            self.fields['characters'].queryset = Character.objects.filter(universe=self.universe).order_by('name')
            self.fields['monsters'].queryset = Monster.objects.filter(universe=self.universe).order_by('name')
            self.fields['items'].queryset = Item.objects.filter(universe=self.universe).order_by('name')
        if self.instance and self.instance.pk:
            self.fields['locations'].initial = self.instance.locations.all()
            self.fields['characters'].initial = self.instance.characters.all()
            self.fields['monsters'].initial = self.instance.monsters.all()

    def _save_reverse_m2m(self, instance):
        instance.locations.set(self.cleaned_data.get('locations', []))
        instance.characters.set(self.cleaned_data.get('characters', []))
        instance.monsters.set(self.cleaned_data.get('monsters', []))


class MonsterForm(BaseLoreEntityForm):
    class Meta:
        model = Monster
        fields = ['name', 'species', 'threat_level', 'habitat', 'description', 'locations', 'factions', 'items']
        widgets = {
            'locations': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'factions': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'items': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.universe:
            self.fields['locations'].queryset = Location.objects.filter(universe=self.universe).order_by('name')
            self.fields['factions'].queryset = Faction.objects.filter(universe=self.universe).order_by('name')
            self.fields['items'].queryset = Item.objects.filter(universe=self.universe).order_by('name')


class ItemForm(BaseLoreEntityForm):
    class Meta:
        model = Item
        fields = ['name', 'item_type', 'rarity', 'description']