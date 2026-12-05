from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from .models import Universe, Character, Location, Faction, Monster, Item
from .forms import (
    UniverseForm, CharacterForm, LocationForm,
    FactionForm, MonsterForm, ItemForm
)


ENTITY_CONFIG = {
    'location': {
        'model': Location,
        'form': LocationForm,
        'label': 'Location',
        'plural': 'Locations',
        'fields': [('Region', 'region'), ('Climate', 'climate')],
        'relations': [
            ('Factions', 'factions', 'faction'),
            ('Monsters', 'monsters', 'monster'),
            ('Items', 'items', 'item'),
        ],
    },
    'faction': {
        'model': Faction,
        'form': FactionForm,
        'label': 'Faction',
        'plural': 'Factions',
        'fields': [('Alignment', 'alignment'), ('Leader', 'leader')],
        'relations': [
            ('Locations', 'locations', 'location'),
            ('Characters', 'characters', 'character'),
            ('Monsters', 'monsters', 'monster'),
            ('Items', 'items', 'item'),
        ],
    },
    'monster': {
        'model': Monster,
        'form': MonsterForm,
        'label': 'Monster',
        'plural': 'Monsters',
        'fields': [('Species', 'species'), ('Threat Level', 'threat_level'), ('Habitat', 'habitat')],
        'relations': [
            ('Locations', 'locations', 'location'),
            ('Factions', 'factions', 'faction'),
            ('Items', 'items', 'item'),
        ],
    },
    'item': {
        'model': Item,
        'form': ItemForm,
        'label': 'Item',
        'plural': 'Items',
        'fields': [('Type', 'item_type'), ('Rarity', 'rarity')],
        'relations': [
            ('Characters', 'characters', 'character'),
            ('Locations', 'locations', 'location'),
            ('Factions', 'factions', 'faction'),
            ('Monsters', 'monsters', 'monster'),
        ],
    },
}


def get_entity_config(entity_type):
    config = ENTITY_CONFIG.get(entity_type)
    if not config:
        raise Http404("Unknown lore entity type.")
    return config


def creator_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if getattr(request.user, 'role', None) != 'creator':
            raise PermissionDenied("Only Creator accounts can access LoreWeaver workspaces.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def landing_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')
    return render(request, 'lore/landing.html')

@login_required
@creator_required
def universe_list(request):
    universes = (
        Universe.objects.filter(creator=request.user)
        .select_related('creator')
        .prefetch_related('characters', 'locations', 'factions', 'monsters', 'items')
        .order_by('-created_at')
    )
    return render(request, 'lore/universe_list.html', {'universes': universes})


@login_required
@creator_required
def universe_detail(request, pk):
    universe = get_object_or_404(
        Universe.objects.select_related('creator').prefetch_related(
            'characters', 'locations', 'factions', 'monsters', 'items'
        ),
        pk=pk,
        creator=request.user,
    )
    return render(request, 'lore/universe_detail.html', {
        'universe': universe,
        'characters': universe.characters.all().order_by('-created_at'),
        'locations': universe.locations.all().order_by('-created_at'),
        'factions': universe.factions.all().order_by('-created_at'),
        'monsters': universe.monsters.all().order_by('-created_at'),
        'items': universe.items.all().order_by('-created_at'),
    })


@login_required
@creator_required
def universe_create(request):
    if request.method == 'POST':
        form = UniverseForm(request.POST, user=request.user)
        if form.is_valid():
            with transaction.atomic():
                universe = form.save(commit=False)
                universe.creator = request.user
                universe.save()
            messages.success(request, f"Universe '{universe.name}' created successfully!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, "Failed to create Universe. Please fix the errors below.")
    else:
        form = UniverseForm(user=request.user)

    return render(request, 'lore/universe_form.html', {
        'form': form,
        'action': 'Create',
    })


@login_required
@creator_required
def universe_update(request, pk):
    universe = get_object_or_404(Universe, pk=pk, creator=request.user)
    if request.method == 'POST':
        form = UniverseForm(request.POST, instance=universe, user=request.user)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            messages.success(request, f"Universe '{universe.name}' updated successfully!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, "Failed to update Universe. Please fix the errors below.")
    else:
        form = UniverseForm(instance=universe, user=request.user)

    return render(request, 'lore/universe_form.html', {
        'form': form,
        'universe': universe,
        'action': 'Edit',
    })


@login_required
@creator_required
def universe_delete(request, pk):
    universe = get_object_or_404(Universe, pk=pk, creator=request.user)
    if request.method == 'POST':
        with transaction.atomic():
            universe_name = universe.name
            universe.delete()
        messages.success(request, f"Universe '{universe_name}' was deleted.")
        return redirect('universe_list')

    return render(request, 'lore/universe_delete.html', {'universe': universe})

@login_required
@creator_required
def character_detail(request, pk):
    character = get_object_or_404(
        Character.objects.select_related('universe').prefetch_related('factions', 'items'),
        pk=pk,
        universe__creator=request.user,
    )
    relations = [
        ('Factions', 'faction', character.factions.all().order_by('name')),
        ('Items', 'item', character.items.all().order_by('name')),
    ]
    return render(request, 'lore/character_detail.html', {
        'character': character,
        'relations': relations,
    })


@login_required
@creator_required
def character_create(request, universe_pk):
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    if request.method == 'POST':
        form = CharacterForm(request.POST, request.FILES, universe=universe)
        if form.is_valid():
            with transaction.atomic():
                character = form.save(commit=False)
                character.universe = universe
                character.save()
                form.save_m2m()
            messages.success(request, f"Character '{character.name}' added to '{universe.name}'!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, "Failed to create Character. Please fix the errors below.")
    else:
        form = CharacterForm(universe=universe)

    return render(request, 'lore/character_form.html', {
        'form': form,
        'universe': universe,
        'action': 'Create',
    })


@login_required
@creator_required
def character_update(request, pk):
    character = get_object_or_404(
        Character.objects.select_related('universe'),
        pk=pk,
        universe__creator=request.user,
    )
    if request.method == 'POST':
        form = CharacterForm(request.POST, request.FILES, instance=character, universe=character.universe)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            messages.success(request, f"Character '{character.name}' updated successfully!")
            return redirect('character_detail', pk=character.pk)
        else:
            messages.error(request, "Failed to update Character. Please fix the errors below.")
    else:
        form = CharacterForm(instance=character, universe=character.universe)

    return render(request, 'lore/character_form.html', {
        'form': form,
        'universe': character.universe,
        'character': character,
        'action': 'Edit',
    })


@login_required
@creator_required
def character_delete(request, pk):
    character = get_object_or_404(
        Character.objects.select_related('universe'),
        pk=pk,
        universe__creator=request.user,
    )
    universe_pk = character.universe.pk
    if request.method == 'POST':
        with transaction.atomic():
            character_name = character.name
            character.delete()
        messages.success(request, f"Character '{character_name}' was deleted.")
        return redirect('universe_detail', pk=universe_pk)

    return render(request, 'lore/character_delete.html', {'character': character})

@login_required
@creator_required
def entity_detail(request, entity_type, pk):
    config = get_entity_config(entity_type)
    entity = get_object_or_404(
        config['model'].objects.select_related('universe'),
        pk=pk,
        universe__creator=request.user,
    )
    details = [
        (label, getattr(entity, field_name))
        for label, field_name in config['fields']
        if getattr(entity, field_name)
    ]
    relations = [
        (rel_label, target_type, getattr(entity, attr_name).all().order_by('name'))
        for rel_label, attr_name, target_type in config['relations']
    ]
    return render(request, 'lore/entity_detail.html', {
        'entity': entity,
        'entity_type': entity_type,
        'entity_label': config['label'],
        'details': details,
        'relations': relations,
    })


@login_required
@creator_required
def entity_create(request, universe_pk, entity_type):
    config = get_entity_config(entity_type)
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    FormClass = config['form']

    if request.method == 'POST':
        form = FormClass(request.POST, request.FILES, universe=universe)
        if form.is_valid():
            with transaction.atomic():
                entity = form.save(commit=False)
                entity.universe = universe
                entity.save()
                form.save_m2m()
            messages.success(request, f"{config['label']} '{entity.name}' added to '{universe.name}'!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, f"Failed to create {config['label']}. Please fix the errors below.")
    else:
        form = FormClass(universe=universe)

    return render(request, 'lore/entity_form.html', {
        'form': form,
        'universe': universe,
        'entity_type': entity_type,
        'entity_label': config['label'],
        'action': 'Create',
    })


@login_required
@creator_required
def entity_update(request, entity_type, pk):
    config = get_entity_config(entity_type)
    entity = get_object_or_404(
        config['model'].objects.select_related('universe'),
        pk=pk,
        universe__creator=request.user,
    )
    FormClass = config['form']

    if request.method == 'POST':
        form = FormClass(request.POST, request.FILES, instance=entity, universe=entity.universe)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            messages.success(request, f"{config['label']} '{entity.name}' updated successfully!")
            return redirect('entity_detail', entity_type=entity_type, pk=entity.pk)
        else:
            messages.error(request, f"Failed to update {config['label']}. Please fix the errors below.")
    else:
        form = FormClass(instance=entity, universe=entity.universe)

    return render(request, 'lore/entity_form.html', {
        'form': form,
        'universe': entity.universe,
        'entity': entity,
        'entity_type': entity_type,
        'entity_label': config['label'],
        'action': 'Edit',
    })


@login_required
@creator_required
def entity_delete(request, entity_type, pk):
    config = get_entity_config(entity_type)
    entity = get_object_or_404(
        config['model'].objects.select_related('universe'),
        pk=pk,
        universe__creator=request.user,
    )
    universe_pk = entity.universe.pk
    if request.method == 'POST':
        with transaction.atomic():
            entity_name = entity.name
            entity.delete()
        messages.success(request, f"{config['label']} '{entity_name}' was deleted.")
        return redirect('universe_detail', pk=universe_pk)

    return render(request, 'lore/entity_delete.html', {
        'entity': entity,
        'entity_type': entity_type,
        'entity_label': config['label'],
    })