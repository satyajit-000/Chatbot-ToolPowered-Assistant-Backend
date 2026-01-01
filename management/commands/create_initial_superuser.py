from django.core.management.base import BaseCommand
from user.models import User
import os

class Command(BaseCommand):
    help = "Create initial superuser if not exists"

    def handle(self, *args, **options):
        username = os.getenv("DJANGO_SUPERUSER_USERNAME", "admin")
        email = os.getenv("DJANGO_SUPERUSER_EMAIL", "admin@example.com")
        password = os.getenv("DJANGO_SUPERUSER_PASSWORD")

        if not password:
            self.stdout.write("Superuser password not set. Skipping.")
            return

        if not User.objects.filter(username=username).exists():
            User.objects.create_superuser(username, email, password)
            self.stdout.write("Superuser created.")
        else:
            self.stdout.write("Superuser already exists.")
