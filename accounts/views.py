from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from .forms import CustomUserCreationForm, FeedbackForm, UserProfileForm
from .models import CustomUser, Feedback
from lore.models import Universe, Character, Location, Faction, Monster, Item


def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful.")
            return redirect('dashboard_router')
        else:
            messages.error(request, "Registration failed. Please check the errors below.")
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {username}!")
                return redirect('dashboard_router')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have successfully logged out.")
    return redirect('login')


@login_required
def dashboard_router(request):
    if request.user.role == 'admin':
        return redirect('admin_dashboard')
    return redirect('creator_dashboard')


@login_required
def creator_dashboard(request):
    if request.user.role != 'creator':
        raise PermissionDenied("Only Creator accounts can access the Creator Dashboard.")

    universes = Universe.objects.filter(creator=request.user).order_by('-updated_at')
    stats = {
        'universes': universes.count(),
        'characters': Character.objects.filter(universe__creator=request.user).count(),
        'locations': Location.objects.filter(universe__creator=request.user).count(),
        'factions': Faction.objects.filter(universe__creator=request.user).count(),
        'monsters': Monster.objects.filter(universe__creator=request.user).count(),
        'items': Item.objects.filter(universe__creator=request.user).count(),
    }
    my_feedback = Feedback.objects.filter(creator=request.user)[:5]

    return render(request, 'accounts/creator_dashboard.html', {
        'stats': stats,
        'recent_universes': universes[:4],
        'my_feedback': my_feedback,
    })


@login_required
def admin_dashboard(request):
    if request.user.role != 'admin':
        raise PermissionDenied("Only Admin accounts can access the Admin Dashboard.")

    feedbacks = Feedback.objects.select_related('creator').all()
    platform_stats = {
        'total_users': CustomUser.objects.count(),
        'creators': CustomUser.objects.filter(role='creator').count(),
        'universes': Universe.objects.count(),
        'new_feedback': feedbacks.filter(status='new').count(),
        'total_feedback': feedbacks.count(),
    }
    return render(request, 'accounts/admin_dashboard.html', {
        'platform_stats': platform_stats,
        'feedbacks': feedbacks,
    })


@login_required
def feedback_create(request):
    if request.user.role != 'creator':
        raise PermissionDenied("Only Creator accounts can submit feedback.")

    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                fb = form.save(commit=False)
                fb.creator = request.user
                fb.save()
            messages.success(request, "Thank you! Your feedback has been sent to the Admin team.")
            return redirect('creator_dashboard')
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FeedbackForm()

    return render(request, 'accounts/feedback_form.html', {'form': form})


@login_required
def feedback_update_status(request, pk):
    if request.user.role != 'admin':
        raise PermissionDenied("Only Admin accounts can update feedback status.")

    fb = get_object_or_404(Feedback, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in ('new', 'reviewed', 'resolved'):
            with transaction.atomic():
                fb.status = new_status
                fb.save()
            messages.success(request, f"Feedback '{fb.subject}' marked as {fb.get_status_display()}.")
    return redirect('admin_dashboard')


@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html')


@login_required
def profile_edit_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            messages.success(request, "Your profile information has been updated!")
            return redirect('profile')
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'accounts/profile_edit.html', {'form': form})


@login_required
def password_change_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        form.fields['old_password'].label = "Current password"
        form.fields['new_password1'].label = "New password"
        form.fields['new_password2'].label = "Confirm new password"
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password has been updated!")
            return redirect('profile')
        else:
            messages.error(request, "Please fix the password errors below.")
    else:
        form = PasswordChangeForm(request.user)
        form.fields['old_password'].label = "Current password"
        form.fields['new_password1'].label = "New password"
        form.fields['new_password2'].label = "Confirm new password"

    return render(request, 'accounts/password_change.html', {'form': form})