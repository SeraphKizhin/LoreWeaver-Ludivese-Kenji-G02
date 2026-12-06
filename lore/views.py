from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from collections import defaultdict
from .models import (
    Universe, Character, Location, Faction, Monster, Item,
    Race, History, CustomCategory, CustomEntry
)
from .forms import (
    UniverseForm, CharacterForm, LocationForm, FactionForm,
    MonsterForm, ItemForm, RaceForm, HistoryForm,
    CustomCategoryForm, CustomEntryForm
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
    'race': {
        'model': Race,
        'form': RaceForm,
        'label': 'Race',
        'plural': 'Races',
        'fields': [('Traits', 'traits'), ('Lifespan', 'lifespan')],
        'relations': [
            ('Histories', 'histories', 'history'),
            ('Locations', 'locations', 'location'),
            ('Factions', 'factions', 'faction'),
        ],
    },
    'history': {
        'model': History,
        'form': HistoryForm,
        'label': 'History',
        'plural': 'Histories',
        'fields': [('Era', 'era')],
        'relations': [],
    },
}

def get_custom_relations_for(obj, is_custom_entry=False):
    """Groups connected CustomEntry objects by their CustomCategory name."""
    grouped = defaultdict(list)
    qs = (
        obj.related_custom_entries.select_related('category').order_by('category__name', 'name')
        if is_custom_entry
        else obj.custom_entries.select_related('category').order_by('category__name', 'name')
    )
    for entry in qs:
        grouped[entry.category.name].append(entry)
    return [(cat_name, 'custom', entries) for cat_name, entries in grouped.items()]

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
            'characters', 'locations', 'factions', 'monsters', 'items',
            'races', 'histories', 'custom_categories__entries'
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
        'races': universe.races.all().order_by('-created_at'),
        'histories': universe.histories.all().order_by('-created_at'),
        'custom_categories': universe.custom_categories.all().order_by('created_at'),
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

    return render(request, 'lore/universe_form.html', {'form': form, 'action': 'Create'})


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

    return render(request, 'lore/universe_form.html', {'form': form, 'universe': universe, 'action': 'Edit'})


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
def universe_add_module(request, universe_pk):
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    return render(request, 'lore/add_module.html', {'universe': universe})


@login_required
@creator_required
def universe_enable_module(request, universe_pk, module_name):
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    if request.method == 'POST':
        with transaction.atomic():
            if module_name == 'history':
                universe.enable_history = True
                universe.save()
                messages.success(request, "History tab added to your Universe!")
            elif module_name == 'race':
                universe.enable_race = True
                universe.save()
                messages.success(request, "Race tab added to your Universe!")
            else:
                raise Http404("Unknown module.")
    return redirect('universe_detail', pk=universe.pk)


@login_required
@creator_required
def custom_category_create(request, universe_pk):
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    if request.method == 'POST':
        form = CustomCategoryForm(request.POST, universe=universe)
        if form.is_valid():
            with transaction.atomic():
                category = form.save(commit=False)
                category.universe = universe
                category.save()
            messages.success(request, f"Custom category '{category.name}' added!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, "Failed to create custom category. Please fix the errors below.")
    else:
        form = CustomCategoryForm(universe=universe)

    return render(request, 'lore/custom_category_form.html', {
        'form': form,
        'universe': universe,
    })

@login_required
@creator_required
def custom_category_delete(request, pk):
    category = get_object_or_404(
        CustomCategory.objects.select_related('universe'),
        pk=pk,
        universe__creator=request.user,
    )
    universe = category.universe

    if request.method == 'POST':
        with transaction.atomic():
            cat_name = category.name
            category.delete()
        messages.success(request, f"Custom category '{cat_name}' was removed.")
        return redirect('universe_detail', pk=universe.pk)

    return render(request, 'lore/custom_category_delete.html', {
        'category': category,
        'universe': universe,
    })

@login_required
@creator_required
def character_detail(request, pk):
    character = get_object_or_404(
        Character.objects.select_related('universe').prefetch_related('factions', 'items', 'custom_entries__category'),
        pk=pk,
        universe__creator=request.user,
    )
    raw_relations = [
        ('Factions', 'faction', list(character.factions.all().order_by('name'))),
        ('Items', 'item', list(character.items.all().order_by('name'))),
    ] + get_custom_relations_for(character)

    relations = [r for r in raw_relations if r[2]]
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

    return render(request, 'lore/character_form.html', {'form': form, 'universe': universe, 'action': 'Create'})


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

    if entity_type == 'history':
        target = entity.get_connected_target()
        raw_relations = [(f'Connected {target[1]}', target[0], [target[2]])] if target else []
    else:
        raw_relations = [
            (rel_label, target_type, list(getattr(entity, attr_name).all().order_by('name')))
            for rel_label, attr_name, target_type in config['relations']
        ]

    raw_relations += get_custom_relations_for(entity)
    relations = [r for r in raw_relations if r[2]]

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

CUSTOM_RELATION_DISPLAY = [
    ('character', 'Characters', 'characters'),
    ('location', 'Locations', 'locations'),
    ('faction', 'Factions', 'factions'),
    ('monster', 'Monsters', 'monsters'),
    ('item', 'Items', 'items'),
    ('race', 'Races', 'races'),
    ('history', 'Histories', 'histories'),
]

@login_required
@creator_required
def custom_entry_detail(request, pk):
    entry = get_object_or_404(
        CustomEntry.objects.select_related('category__universe'),
        pk=pk,
        category__universe__creator=request.user,
    )
    details = [
        (label, entry.field_values.get(label, ''))
        for label in entry.category.fields_config
        if entry.field_values.get(label, '')
    ]
    enabled_relations = set(entry.category.relations_config)
    raw_relations = [
        (rel_label, rel_key, list(getattr(entry, attr_name).all().order_by('name')))
        for rel_key, rel_label, attr_name in CUSTOM_RELATION_DISPLAY
        if rel_key in enabled_relations
    ] + get_custom_relations_for(entry, is_custom_entry=True)

    relations = [r for r in raw_relations if r[2]]
    return render(request, 'lore/custom_entry_detail.html', {
        'entry': entry,
        'category': entry.category,
        'universe': entry.category.universe,
        'details': details,
        'relations': relations,
    })

@login_required
@creator_required
def custom_entry_create(request, category_pk):
    category = get_object_or_404(
        CustomCategory.objects.select_related('universe'),
        pk=category_pk,
        universe__creator=request.user,
    )
    if request.method == 'POST':
        form = CustomEntryForm(request.POST, request.FILES, category=category)
        if form.is_valid():
            with transaction.atomic():
                entry = form.save(commit=False)
                entry.category = category
                entry.save()
                form.save_m2m()
            messages.success(request, f"{category.name} entry '{entry.name}' created!")
            return redirect('universe_detail', pk=category.universe.pk)
        else:
            messages.error(request, f"Failed to create {category.name} entry. Please fix the errors below.")
    else:
        form = CustomEntryForm(category=category)

    return render(request, 'lore/custom_entry_form.html', {
        'form': form,
        'category': category,
        'universe': category.universe,
        'action': 'Create',
    })


@login_required
@creator_required
def custom_entry_update(request, pk):
    entry = get_object_or_404(
        CustomEntry.objects.select_related('category__universe'),
        pk=pk,
        category__universe__creator=request.user,
    )
    if request.method == 'POST':
        form = CustomEntryForm(request.POST, request.FILES, instance=entry, category=entry.category)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            messages.success(request, f"'{entry.name}' updated successfully!")
            return redirect('custom_entry_detail', pk=entry.pk)
        else:
            messages.error(request, "Failed to update entry. Please fix the errors below.")
    else:
        form = CustomEntryForm(instance=entry, category=entry.category)

    return render(request, 'lore/custom_entry_form.html', {
        'form': form,
        'entry': entry,
        'category': entry.category,
        'universe': entry.category.universe,
        'action': 'Edit',
    })


@login_required
@creator_required
def custom_entry_delete(request, pk):
    entry = get_object_or_404(
        CustomEntry.objects.select_related('category', 'category__universe'),
        pk=pk,
        category__universe__creator=request.user,
    )
    universe = entry.category.universe
    category = entry.category

    if request.method == 'POST':
        with transaction.atomic():
            entry_name = entry.name
            entry.delete()
        messages.success(request, f"{category.name} '{entry_name}' was deleted.")
        return redirect('universe_detail', pk=universe.pk)

    return render(request, 'lore/custom_entry_delete.html', {
        'entry': entry,
        'category': category,
        'universe': universe,
    })

@login_required
@creator_required
def remove_optional_module(request, universe_pk, module_name):
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    module_labels = {
        'history': 'History',
        'race': 'Race',
    }
    if module_name not in module_labels:
        return redirect('universe_detail', pk=universe.pk)

    module_label = module_labels[module_name]

    if request.method == 'POST':
        with transaction.atomic():
            if module_name == 'history':
                universe.enable_history = False
                universe.save(update_fields=['enable_history'])
            elif module_name == 'race':
                universe.enable_race = False
                universe.save(update_fields=['enable_race'])
        messages.success(request, f"{module_label} tab removed from this Universe.")
        return redirect('universe_detail', pk=universe.pk)

    return render(request, 'lore/optional_module_delete.html', {
        'universe': universe,
        'module_name': module_name,
        'module_label': module_label,
    })