from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    # Add custom fields
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    is_premium = models.BooleanField(default=False)
    email = models.EmailField(blank=False, null=False)


    def __str__(self):
        return self.username
