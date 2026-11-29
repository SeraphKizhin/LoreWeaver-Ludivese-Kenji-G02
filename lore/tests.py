from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Universe, Character

User = get_user_model()


class LoreCoreFeatureTests(TestCase):
    def setUp(self):
        self.creator_a = User.objects.create_user(
            username='creator_a',
            email='a@example.com',
            password='TestPassword123!',
            role='creator',
        )
        self.creator_b = User.objects.create_user(
            username='creator_b',
            email='b@example.com',
            password='TestPassword123!',
            role='creator',
        )
        self.admin_user = User.objects.create_user(
            username='admin_user',
            email='admin@example.com',
            password='TestPassword123!',
            role='admin',
        )

        self.universe_a = Universe.objects.create(
            name='Aethelgard',
            description='A high fantasy realm.',
            creator=self.creator_a,
        )
        self.character_a = Character.objects.create(
            universe=self.universe_a,
            name='Lyra Vance',
            aliases='The Weaver',
            role='Protagonist',
            description='Master archivist of the realm.',
        )

    def test_01_create_universe_valid(self):
        self.client.login(username='creator_a', password='TestPassword123!')
        response = self.client.post(reverse('universe_create'), {
            'name': 'Chronos Rift',
            'description': 'A sci-fi multiverse.',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Universe.objects.filter(name='Chronos Rift', creator=self.creator_a).exists()
        )

    def test_02_create_universe_invalid_short_name(self):
        self.client.login(username='creator_a', password='TestPassword123!')
        response = self.client.post(reverse('universe_create'), {
            'name': 'A',
            'description': 'Too short.',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Universe.objects.filter(name='A').exists())
        self.assertFormError(
            response.context['form'],
            'name',
            'Universe name must be at least 2 non-space characters.',
        )

    def test_03_create_universe_duplicate_name_rejected(self):
        self.client.login(username='creator_a', password='TestPassword123!')
        response = self.client.post(reverse('universe_create'), {
            'name': 'Aethelgard',
            'description': 'Duplicate universe.',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Universe.objects.filter(creator=self.creator_a, name='Aethelgard').count(), 1
        )
        self.assertFormError(
            response.context['form'],
            'name',
            'You already have a Universe with this name.',
        )

    def test_04_universe_list_requires_login(self):
        response = self.client.get(reverse('universe_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.url)

    def test_05_non_creator_role_blocked(self):
        self.client.login(username='admin_user', password='TestPassword123!')
        response = self.client.get(reverse('universe_list'))
        self.assertEqual(response.status_code, 403)

    def test_06_cannot_view_other_users_universe(self):
        self.client.login(username='creator_b', password='TestPassword123!')
        response = self.client.get(reverse('universe_detail', args=[self.universe_a.pk]))
        self.assertEqual(response.status_code, 404)

    def test_07_cannot_edit_other_users_universe(self):
        self.client.login(username='creator_b', password='TestPassword123!')
        response = self.client.post(
            reverse('universe_update', args=[self.universe_a.pk]),
            {'name': 'Hacked Name', 'description': 'Unauthorized edit'},
        )
        self.assertEqual(response.status_code, 404)
        self.universe_a.refresh_from_db()
        self.assertEqual(self.universe_a.name, 'Aethelgard')

    def test_08_update_universe_valid(self):
        self.client.login(username='creator_a', password='TestPassword123!')
        response = self.client.post(
            reverse('universe_update', args=[self.universe_a.pk]),
            {'name': 'Aethelgard Reborn', 'description': 'Updated lore.'},
        )
        self.assertEqual(response.status_code, 302)
        self.universe_a.refresh_from_db()
        self.assertEqual(self.universe_a.name, 'Aethelgard Reborn')

    def test_09_delete_universe_requires_post(self):
        self.client.login(username='creator_a', password='TestPassword123!')
        get_response = self.client.get(reverse('universe_delete', args=[self.universe_a.pk]))
        self.assertEqual(get_response.status_code, 200)
        self.assertTrue(Universe.objects.filter(pk=self.universe_a.pk).exists())

        post_response = self.client.post(reverse('universe_delete', args=[self.universe_a.pk]))
        self.assertEqual(post_response.status_code, 302)
        self.assertFalse(Universe.objects.filter(pk=self.universe_a.pk).exists())

    def test_10_create_character_valid_and_isolation(self):
        self.client.login(username='creator_a', password='TestPassword123!')
        response = self.client.post(
            reverse('character_create', args=[self.universe_a.pk]),
            {
                'name': 'Kaelen Thorn',
                'aliases': 'Iron Fang',
                'role': 'Antagonist',
                'description': 'Rival faction leader.',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Character.objects.filter(universe=self.universe_a, name='Kaelen Thorn').exists()
        )

        self.client.login(username='creator_b', password='TestPassword123!')
        blocked_response = self.client.get(
            reverse('character_detail', args=[self.character_a.pk])
        )
        self.assertEqual(blocked_response.status_code, 404)