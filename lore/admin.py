from django.contrib import admin
from .models import Universe, Character, Location, Faction, Monster, Item

admin.site.register(Universe)
admin.site.register(Character)
admin.site.register(Location)
admin.site.register(Faction)
admin.site.register(Monster)
admin.site.register(Item)