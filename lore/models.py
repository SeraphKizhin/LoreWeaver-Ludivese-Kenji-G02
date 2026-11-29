from django.db import models
from django.conf import settings
from django.core.validators import MinLengthValidator


class Universe(models.Model):
    name = models.CharField(
        max_length=200,
        validators=[MinLengthValidator(2, "Universe name must be at least 2 characters.")],
    )
    description = models.TextField(blank=True, default='')
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='universes',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['creator', 'name'],
                name='unique_universe_name_per_creator',
            )
        ]

    def __str__(self):
        return self.name


class Character(models.Model):
    ROLE_CHOICES = [
        ('Protagonist', 'Protagonist'),
        ('Antagonist', 'Antagonist'),
        ('Supporting', 'Supporting'),
        ('Minor', 'Minor'),
    ]

    universe = models.ForeignKey(
        Universe,
        on_delete=models.CASCADE,
        related_name='characters',
    )
    name = models.CharField(
        max_length=200,
        validators=[MinLengthValidator(2, "Character name must be at least 2 characters.")],
    )
    aliases = models.CharField(max_length=255, blank=True, default='')
    role = models.CharField(
        max_length=100,
        choices=ROLE_CHOICES,
        default='Supporting',
        blank=True,
    )
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_character_name_per_universe',
            )
        ]

    def __str__(self):
        return self.name