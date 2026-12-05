from django.db import models
from django.conf import settings


class Universe(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='universes'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['creator', 'name'],
                name='unique_universe_name_per_creator'
            )
        ]

    def __str__(self):
        return self.name


class Character(models.Model):
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='characters')
    name = models.CharField(max_length=200)
    aliases = models.CharField(max_length=255, blank=True, null=True)
    role = models.CharField(max_length=100, blank=True, null=True, help_text="e.g., Protagonist, Antagonist, Supporting")
    description = models.TextField(blank=True, null=True)
    image_data = models.TextField(blank=True, null=True)
    factions = models.ManyToManyField('Faction', blank=True, related_name='characters')
    items = models.ManyToManyField('Item', blank=True, related_name='characters')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_character_name_per_universe'
            )
        ]

    def __str__(self):
        return self.name


class Location(models.Model):
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='locations')
    name = models.CharField(max_length=200)
    region = models.CharField(max_length=150, blank=True, null=True, help_text="e.g., Northern Wastes, Capital District")
    climate = models.CharField(max_length=100, blank=True, null=True, help_text="e.g., Tundra, Tropical, Volcanic")
    description = models.TextField(blank=True, null=True)
    image_data = models.TextField(blank=True, null=True)
    factions = models.ManyToManyField('Faction', blank=True, related_name='locations')
    items = models.ManyToManyField('Item', blank=True, related_name='locations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_location_name_per_universe'
            )
        ]

    def __str__(self):
        return self.name


class Faction(models.Model):
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='factions')
    name = models.CharField(max_length=200)
    alignment = models.CharField(max_length=100, blank=True, null=True, help_text="e.g., Lawful Good, Neutral, Hostile")
    leader = models.CharField(max_length=150, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    image_data = models.TextField(blank=True, null=True)
    items = models.ManyToManyField('Item', blank=True, related_name='factions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_faction_name_per_universe'
            )
        ]

    def __str__(self):
        return self.name


class Monster(models.Model):
    THREAT_CHOICES = (
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Boss', 'Boss / Legendary'),
    )
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='monsters')
    name = models.CharField(max_length=200)
    species = models.CharField(max_length=150, blank=True, null=True, help_text="e.g., Dragon, Undead, Beast")
    threat_level = models.CharField(max_length=20, choices=THREAT_CHOICES, default='Medium')
    habitat = models.CharField(max_length=150, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    image_data = models.TextField(blank=True, null=True)
    locations = models.ManyToManyField('Location', blank=True, related_name='monsters')
    factions = models.ManyToManyField('Faction', blank=True, related_name='monsters')
    items = models.ManyToManyField('Item', blank=True, related_name='monsters')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_monster_name_per_universe'
            )
        ]

    def __str__(self):
        return self.name


class Item(models.Model):
    RARITY_CHOICES = (
        ('Common', 'Common'),
        ('Uncommon', 'Uncommon'),
        ('Rare', 'Rare'),
        ('Epic', 'Epic'),
        ('Legendary', 'Legendary'),
    )
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=200)
    item_type = models.CharField(max_length=100, blank=True, null=True, help_text="e.g., Weapon, Relic, Potion, Armor")
    rarity = models.CharField(max_length=20, choices=RARITY_CHOICES, default='Common')
    description = models.TextField(blank=True, null=True)
    image_data = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_item_name_per_universe'
            )
        ]

    def __str__(self):
        return self.name