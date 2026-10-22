from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Exactly two roles (PRD §3). One barber, created by seed data; clients self-register."""

    class Role(models.TextChoices):
        BARBER = 'barber', 'Barber'
        CLIENT = 'client', 'Client'

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.CLIENT)

    @property
    def is_barber(self):
        return self.role == self.Role.BARBER
