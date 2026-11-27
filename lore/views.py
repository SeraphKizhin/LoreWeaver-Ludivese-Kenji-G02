from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Universe, Character
from .forms import UniverseForm, CharacterForm


def landing_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')
    return render(request, 'lore/landing.html')

@login_required
def universe_list(request):
    universes = Universe.objects.filter(creator=request.user).order_by('-created_at')
    return render(request, 'lore/universe_list.html', {'universes': universes})


@login_required
def universe_detail(request, pk):
    universe = get_object_or_404(Universe, pk=pk, creator=request.user)
    characters = universe.characters.all().order_by('-created_at')
    return render(request, 'lore/universe_detail.html', {
        'universe': universe,
        'characters': characters,
    })


@login_required
def universe_create(request):
    if request.method == 'POST':
        form = UniverseForm(request.POST)
        if form.is_valid():
            universe = form.save(commit=False)
            universe.creator = request.user
            universe.save()
            messages.success(request, f"Universe '{universe.name}' created successfully!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, "Failed to create Universe. Please check the form.")
    else:
        form = UniverseForm()

    return render(request, 'lore/universe_form.html', {
        'form': form,
        'action': 'Create',
    })


@login_required
def universe_update(request, pk):
    universe = get_object_or_404(Universe, pk=pk, creator=request.user)
    if request.method == 'POST':
        form = UniverseForm(request.POST, instance=universe)
        if form.is_valid():
            form.save()
            messages.success(request, f"Universe '{universe.name}' updated successfully!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, "Failed to update Universe. Please check the form.")
    else:
        form = UniverseForm(instance=universe)

    return render(request, 'lore/universe_form.html', {
        'form': form,
        'universe': universe,
        'action': 'Edit',
    })


@login_required
def universe_delete(request, pk):
    universe = get_object_or_404(Universe, pk=pk, creator=request.user)
    if request.method == 'POST':
        universe_name = universe.name
        universe.delete()
        messages.success(request, f"Universe '{universe_name}' was deleted.")
        return redirect('universe_list')

    return render(request, 'lore/universe_delete.html', {'universe': universe})

@login_required
def character_detail(request, pk):
    character = get_object_or_404(Character, pk=pk, universe__creator=request.user)
    return render(request, 'lore/character_detail.html', {'character': character})


@login_required
def character_create(request, universe_pk):
    universe = get_object_or_404(Universe, pk=universe_pk, creator=request.user)
    if request.method == 'POST':
        form = CharacterForm(request.POST)
        if form.is_valid():
            character = form.save(commit=False)
            character.universe = universe
            character.save()
            messages.success(request, f"Character '{character.name}' added to '{universe.name}'!")
            return redirect('universe_detail', pk=universe.pk)
        else:
            messages.error(request, "Failed to create Character. Please check the form.")
    else:
        form = CharacterForm()

    return render(request, 'lore/character_form.html', {
        'form': form,
        'universe': universe,
        'action': 'Create',
    })


@login_required
def character_update(request, pk):
    character = get_object_or_404(Character, pk=pk, universe__creator=request.user)
    if request.method == 'POST':
        form = CharacterForm(request.POST, instance=character)
        if form.is_valid():
            form.save()
            messages.success(request, f"Character '{character.name}' updated successfully!")
            return redirect('character_detail', pk=character.pk)
        else:
            messages.error(request, "Failed to update Character. Please check the form.")
    else:
        form = CharacterForm(instance=character)

    return render(request, 'lore/character_form.html', {
        'form': form,
        'universe': character.universe,
        'character': character,
        'action': 'Edit',
    })


@login_required
def character_delete(request, pk):
    character = get_object_or_404(Character, pk=pk, universe__creator=request.user)
    universe_pk = character.universe.pk
    if request.method == 'POST':
        character_name = character.name
        character.delete()
        messages.success(request, f"Character '{character_name}' was deleted.")
        return redirect('universe_detail', pk=universe_pk)

    return render(request, 'lore/character_delete.html', {'character': character})