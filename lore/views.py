from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from .models import Universe, Character
from .forms import UniverseForm, CharacterForm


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
        .prefetch_related('characters')
        .order_by('-created_at')
    )
    return render(request, 'lore/universe_list.html', {'universes': universes})


@login_required
@creator_required
def universe_detail(request, pk):
    universe = get_object_or_404(
        Universe.objects.select_related('creator').prefetch_related('characters'),
        pk=pk,
        creator=request.user,
    )
    characters = universe.characters.all().order_by('-created_at')
    return render(request, 'lore/universe_detail.html', {
        'universe': universe,
        'characters': characters,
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
        Character.objects.select_related('universe'),
        pk=pk,
        universe__creator=request.user,
    )
    return render(request, 'lore/character_detail.html', {'character': character})


@login_required
@creator_required
def character_create(request, universe_pk):
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    if request.method == 'POST':
        form = CharacterForm(request.POST, universe=universe)
        if form.is_valid():
            with transaction.atomic():
                character = form.save(commit=False)
                character.universe = universe
                character.save()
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
        form = CharacterForm(request.POST, instance=character, universe=character.universe)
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