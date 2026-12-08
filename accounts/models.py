from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('creator', 'Creator'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='creator')
    contact_number = models.CharField(max_length=15, blank=True, null=True)
    profile_photo = models.ImageField(upload_to='profile_photos/', blank=True, null=True)
    profile_photo_data = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.username

class Feedback(models.Model):
    CATEGORY_CHOICES = (
        ('suggestion', 'Feature Suggestion'),
        ('bug', 'Bug Report'),
        ('general', 'General Feedback'),
    )
    STATUS_CHOICES = (
        ('new', 'New'),
        ('reviewed', 'Reviewed'),
        ('resolved', 'Resolved'),
    )

    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feedbacks'
    )
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='suggestion')
    subject = models.CharField(max_length=150)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_category_display()}] {self.subject} by {self.creator.username}"