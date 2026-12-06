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
    enable_history = models.BooleanField(default=False)
    enable_race = models.BooleanField(default=False)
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


class Race(models.Model):
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='races')
    name = models.CharField(max_length=200)
    traits = models.CharField(max_length=255, blank=True, null=True, help_text="e.g., Night Vision, Fire Resistance")
    lifespan = models.CharField(max_length=100, blank=True, null=True, help_text="e.g., 80 years, Immortal")
    description = models.TextField(blank=True, null=True)
    image_data = models.TextField(blank=True, null=True)
    locations = models.ManyToManyField('Location', blank=True, related_name='races')
    factions = models.ManyToManyField('Faction', blank=True, related_name='races')
    characters = models.ManyToManyField('Character', blank=True, related_name='races')
    monsters = models.ManyToManyField('Monster', blank=True, related_name='races')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_race_name_per_universe'
            )
        ]

    def __str__(self):
        return self.name


class History(models.Model):
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='histories')
    name = models.CharField(max_length=200)
    era = models.CharField(max_length=150, blank=True, null=True, help_text="e.g., First Age, Year 412")
    description = models.TextField(blank=True, null=True)
    image_data = models.TextField(blank=True, null=True)
    connected_character = models.ForeignKey('Character', on_delete=models.SET_NULL, blank=True, null=True, related_name='histories')
    connected_location = models.ForeignKey('Location', on_delete=models.SET_NULL, blank=True, null=True, related_name='histories')
    connected_faction = models.ForeignKey('Faction', on_delete=models.SET_NULL, blank=True, null=True, related_name='histories')
    connected_monster = models.ForeignKey('Monster', on_delete=models.SET_NULL, blank=True, null=True, related_name='histories')
    connected_item = models.ForeignKey('Item', on_delete=models.SET_NULL, blank=True, null=True, related_name='histories')
    connected_race = models.ForeignKey('Race', on_delete=models.SET_NULL, blank=True, null=True, related_name='histories')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_history_name_per_universe'
            )
        ]

    def get_connected_target(self):
        """Returns (entity_type, label, object) for the single connected entity, or None."""
        mapping = [
            ('character', 'Character', self.connected_character),
            ('location', 'Location', self.connected_location),
            ('faction', 'Faction', self.connected_faction),
            ('monster', 'Monster', self.connected_monster),
            ('item', 'Item', self.connected_item),
            ('race', 'Race', self.connected_race),
        ]
        for etype, label, obj in mapping:
            if obj is not None:
                return (etype, label, obj)
        return None

    def __str__(self):
        return self.name


class CustomCategory(models.Model):
    universe = models.ForeignKey(Universe, on_delete=models.CASCADE, related_name='custom_categories')
    name = models.CharField(max_length=100)
    fields_config = models.JSONField(default=list, blank=True)
    relations_config = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['universe', 'name'],
                name='unique_custom_category_per_universe'
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.universe.name})"


class CustomEntry(models.Model):
    category = models.ForeignKey(CustomCategory, on_delete=models.CASCADE, related_name='entries')
    name = models.CharField(max_length=200)
    image_data = models.TextField(blank=True, null=True)
    field_values = models.JSONField(default=dict, blank=True)
    characters = models.ManyToManyField('Character', blank=True, related_name='custom_entries')
    locations = models.ManyToManyField('Location', blank=True, related_name='custom_entries')
    factions = models.ManyToManyField('Faction', blank=True, related_name='custom_entries')
    monsters = models.ManyToManyField('Monster', blank=True, related_name='custom_entries')
    items = models.ManyToManyField('Item', blank=True, related_name='custom_entries')
    races = models.ManyToManyField('Race', blank=True, related_name='custom_entries')
    histories = models.ManyToManyField('History', blank=True, related_name='custom_entries')
    related_custom_entries = models.ManyToManyField('self', symmetrical=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['category', 'name'],
                name='unique_custom_entry_per_category'
            )
        ]

    def __str__(self):
        return self.name