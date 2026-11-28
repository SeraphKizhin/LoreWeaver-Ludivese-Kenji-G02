from django import forms
from .models import Universe, Character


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


class CharacterForm(forms.ModelForm):
    class Meta:
        model = Character
        fields = ['name', 'aliases', 'role', 'description']

    def __init__(self, *args, **kwargs):
        self.universe = kwargs.pop('universe', None)
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 2:
            raise forms.ValidationError("Character name must be at least 2 non-space characters.")

        if self.universe:
            qs = Character.objects.filter(universe=self.universe, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("A Character with this name already exists in this Universe.")
        return name