import base64
from io import BytesIO
from PIL import Image
from django import forms
from .models import (
    Universe, Character, Location, Faction, Monster, Item,
    Race, History, CustomCategory, CustomEntry
)


CUSTOM_FIELD_CHOICES = [
    ('Description', 'Description (Long Text)'),
    ('Region', 'Region'),
    ('Climate', 'Climate'),
    ('Era', 'Era / Timeline'),
    ('Alignment', 'Alignment'),
    ('Leader', 'Leader'),
    ('Traits', 'Traits / Abilities'),
    ('Type', 'Type / Category'),
    ('Rarity', 'Rarity'),
    ('Habitat', 'Habitat'),
    ('Notes', 'Additional Notes (Long Text)'),
]

CUSTOM_RELATION_CHOICES = [
    ('character', 'Characters'),
    ('location', 'Locations'),
    ('faction', 'Factions'),
    ('monster', 'Monsters'),
    ('item', 'Items'),
    ('race', 'Races'),
    ('history', 'Histories'),
]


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

        if self.universe and hasattr(self._meta.model, 'universe'):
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

    def _process_image(self, instance):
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

    def save(self, commit=True):
        instance = super().save(commit=False)
        self._process_image(instance)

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


class RaceForm(BaseLoreEntityForm):
    histories = forms.ModelMultipleChoiceField(
        queryset=History.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        label="Histories"
    )

    class Meta:
        model = Race
        fields = ['name', 'traits', 'lifespan', 'description', 'locations', 'factions', 'characters', 'monsters']
        widgets = {
            'locations': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'factions': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'characters': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'monsters': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.universe:
            self.fields['locations'].queryset = Location.objects.filter(universe=self.universe).order_by('name')
            self.fields['factions'].queryset = Faction.objects.filter(universe=self.universe).order_by('name')
            self.fields['characters'].queryset = Character.objects.filter(universe=self.universe).order_by('name')
            self.fields['monsters'].queryset = Monster.objects.filter(universe=self.universe).order_by('name')
            self.fields['histories'].queryset = History.objects.filter(universe=self.universe).order_by('name')
        if self.instance and self.instance.pk:
            self.fields['histories'].initial = self.instance.histories.all()

    def _save_reverse_m2m(self, instance):
        selected_histories = self.cleaned_data.get('histories', [])
        instance.histories.exclude(pk__in=selected_histories).update(connected_race=None)
        for h in selected_histories:
            h.connected_character = None
            h.connected_location = None
            h.connected_faction = None
            h.connected_monster = None
            h.connected_item = None
            h.connected_race = instance
            h.save()


class HistoryForm(BaseLoreEntityForm):
    connected_target = forms.ChoiceField(
        required=False,
        label="Connected Entity (Max 1)",
        help_text="A History entry can connect to at most one Lore entity."
    )

    class Meta:
        model = History
        fields = ['name', 'era', 'description']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [('', '--- None ---')]
        if self.universe:
            groups = [
                ('Characters', 'character', Character.objects.filter(universe=self.universe).order_by('name')),
                ('Locations', 'location', Location.objects.filter(universe=self.universe).order_by('name')),
                ('Factions', 'faction', Faction.objects.filter(universe=self.universe).order_by('name')),
                ('Monsters', 'monster', Monster.objects.filter(universe=self.universe).order_by('name')),
                ('Items', 'item', Item.objects.filter(universe=self.universe).order_by('name')),
                ('Races', 'race', Race.objects.filter(universe=self.universe).order_by('name')),
            ]
            for group_label, prefix, qs in groups:
                group_opts = [(f"{prefix}:{obj.pk}", obj.name) for obj in qs]
                if group_opts:
                    choices.append((group_label, group_opts))
        self.fields['connected_target'].choices = choices

        if self.instance and self.instance.pk:
            target = self.instance.get_connected_target()
            if target:
                etype, _, obj = target
                self.fields['connected_target'].initial = f"{etype}:{obj.pk}"

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.connected_character = None
        instance.connected_location = None
        instance.connected_faction = None
        instance.connected_monster = None
        instance.connected_item = None
        instance.connected_race = None

        target = self.cleaned_data.get('connected_target')
        if target and ':' in target and self.universe:
            etype, pk_str = target.split(':', 1)
            pk = int(pk_str)
            if etype == 'character':
                instance.connected_character = Character.objects.filter(pk=pk, universe=self.universe).first()
            elif etype == 'location':
                instance.connected_location = Location.objects.filter(pk=pk, universe=self.universe).first()
            elif etype == 'faction':
                instance.connected_faction = Faction.objects.filter(pk=pk, universe=self.universe).first()
            elif etype == 'monster':
                instance.connected_monster = Monster.objects.filter(pk=pk, universe=self.universe).first()
            elif etype == 'item':
                instance.connected_item = Item.objects.filter(pk=pk, universe=self.universe).first()
            elif etype == 'race':
                instance.connected_race = Race.objects.filter(pk=pk, universe=self.universe).first()

        if commit:
            instance.save()
        return instance

class CustomCategoryForm(forms.ModelForm):
    selected_fields = forms.MultipleChoiceField(
        choices=CUSTOM_FIELD_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        label="Fillable Fields"
    )
    extra_fields = forms.CharField(
        required=False,
        label="Additional Custom Fields (Optional)",
        help_text="Comma-separated field names, e.g.: Power Level, Origin, Weaknesses"
    )
    selected_relations = forms.MultipleChoiceField(
        choices=CUSTOM_RELATION_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        label="Connect To Relations"
    )

    class Meta:
        model = CustomCategory
        fields = ['name']

    def __init__(self, *args, **kwargs):
        self.universe = kwargs.pop('universe', None)
        super().__init__(*args, **kwargs)
        choices = list(CUSTOM_RELATION_CHOICES)
        if self.universe:
            existing_cats = CustomCategory.objects.filter(universe=self.universe).order_by('name')
            if self.instance.pk:
                existing_cats = existing_cats.exclude(pk=self.instance.pk)
            for cat in existing_cats:
                choices.append((f"custom:{cat.pk}", f"{cat.name} (Custom)"))
        self.fields['selected_relations'].choices = choices

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 2:
            raise forms.ValidationError("Category name must be at least 2 non-space characters.")
        if self.universe:
            qs = CustomCategory.objects.filter(universe=self.universe, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("A custom category with this name already exists in this Universe.")
        return name

    def save(self, commit=True):
        instance = super().save(commit=False)
        fields_list = list(self.cleaned_data.get('selected_fields', []))
        extra = self.cleaned_data.get('extra_fields', '')
        for item in extra.split(','):
            cleaned = item.strip()
            if cleaned and cleaned not in fields_list:
                fields_list.append(cleaned)
        instance.fields_config = fields_list
        instance.relations_config = list(self.cleaned_data.get('selected_relations', []))
        if commit:
            instance.save()
        return instance


class CustomEntryForm(BaseLoreEntityForm):
    RELATION_FIELD_MAP = {
        'character': ('characters', Character),
        'location': ('locations', Location),
        'faction': ('factions', Faction),
        'monster': ('monsters', Monster),
        'item': ('items', Item),
        'race': ('races', Race),
        'history': ('histories', History),
    }

    class Meta:
        model = CustomEntry
        fields = ['name', 'characters', 'locations', 'factions', 'monsters', 'items', 'races', 'histories']
        widgets = {
            'characters': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'locations': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'factions': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'monsters': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'items': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'races': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
            'histories': forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
        }

    def __init__(self, *args, **kwargs):
        self.category = kwargs.pop('category')
        kwargs['universe'] = self.category.universe
        super().__init__(*args, **kwargs)
        self.custom_relation_fields = []

        existing_values = self.instance.field_values if (self.instance and self.instance.pk) else {}
        for idx, field_label in enumerate(self.category.fields_config):
            key = f"custom_field_{idx}"
            is_long = field_label.lower() in ('description', 'notes', 'lore', 'backstory', 'summary')
            self.fields[key] = forms.CharField(
                required=False,
                label=field_label,
                initial=existing_values.get(field_label, ''),
                widget=forms.Textarea(attrs={'rows': 3}) if is_long else forms.TextInput()
            )

        enabled_relations = set(self.category.relations_config)
        for rel_key, (model_field, model_cls) in self.RELATION_FIELD_MAP.items():
            if rel_key in enabled_relations:
                self.fields[model_field].queryset = model_cls.objects.filter(
                    universe=self.universe
                ).order_by('name')
            else:
                self.fields.pop(model_field, None)

        for rel_key in self.category.relations_config:
            if rel_key.startswith('custom:'):
                target_cat_pk = int(rel_key.split(':', 1)[1])
                target_cat = CustomCategory.objects.filter(pk=target_cat_pk, universe=self.universe).first()
                if target_cat:
                    field_name = f"custom_rel_{target_cat.pk}"
                    qs = CustomEntry.objects.filter(category=target_cat).order_by('name')
                    if self.instance and self.instance.pk:
                        qs = qs.exclude(pk=self.instance.pk)
                    self.fields[field_name] = forms.ModelMultipleChoiceField(
                        queryset=qs,
                        required=False,
                        widget=forms.CheckboxSelectMultiple(attrs={'class': 'relation-checkboxes'}),
                        label=target_cat.name,
                    )
                    if self.instance and self.instance.pk:
                        self.fields[field_name].initial = self.instance.related_custom_entries.filter(category=target_cat)
                    self.custom_relation_fields.append((field_name, target_cat))

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 2:
            raise forms.ValidationError("Name must be at least 2 non-space characters.")
        qs = CustomEntry.objects.filter(category=self.category, name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(f"An entry with this name already exists in {self.category.name}.")
        return name

    def _save_reverse_m2m(self, instance):
        for field_name, target_cat in self.custom_relation_fields:
            selected = list(self.cleaned_data.get(field_name, []))
            existing_in_cat = instance.related_custom_entries.filter(category=target_cat)
            instance.related_custom_entries.remove(*existing_in_cat)
            if selected:
                instance.related_custom_entries.add(*selected)

    def save(self, commit=True):
        instance = super().save(commit=False)
        values = {}
        for idx, field_label in enumerate(self.category.fields_config):
            key = f"custom_field_{idx}"
            values[field_label] = self.cleaned_data.get(key, '').strip()
        instance.field_values = values
        if commit:
            instance.save()
            self.save_m2m()
        return instance