import getpass
import os

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User


class Command(BaseCommand):
    help = 'Create the one barber account (PRD §3). Password from BARBER_PASSWORD, or prompted.'

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True)
        parser.add_argument('--name', required=True)

    def handle(self, *args, email, name, **options):
        email = email.lower()
        if User.objects.filter(role=User.Role.BARBER).exists():
            raise CommandError('A barber account already exists. There is only one.')
        if User.objects.filter(username=email).exists():
            raise CommandError(f'An account with {email} already exists.')

        password = os.environ.get('BARBER_PASSWORD') or self._prompt()
        candidate = User(username=email, email=email, first_name=name)
        try:
            password_validation.validate_password(password, candidate)
        except ValidationError as error:
            raise CommandError(' '.join(error.messages))

        User.objects.create_user(
            username=email, email=email, password=password, first_name=name, role=User.Role.BARBER,
        )
        self.stdout.write(self.style.SUCCESS(f'Barber account created for {email}.'))

    def _prompt(self):
        password = getpass.getpass('Password: ')
        if password != getpass.getpass('Password again: '):
            raise CommandError("The passwords don't match.")
        return password
