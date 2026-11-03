import json
import os
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.core.management.base import BaseCommand, CommandError

API = 'https://calendarific.com/api/v2/holidays'


class Command(BaseCommand):
    help = 'One call to Calendarific for public holidays (D09). Key from CALENDARIFIC_KEY.'

    def add_arguments(self, parser):
        parser.add_argument('--country', default='US')
        parser.add_argument('--year', default='2026')
        parser.add_argument('--month', default='')

    def handle(self, *args, country, year, month, **options):
        key = os.environ.get('CALENDARIFIC_KEY')
        if not key:
            raise CommandError('Set CALENDARIFIC_KEY first.')

        params = {'api_key': key, 'country': country, 'year': year}
        if month:
            params['month'] = month
        url = f'{API}?{urlencode(params)}'
        # The key travels in the URL, so it is replaced before anything is printed.
        self.stdout.write(f'GET {url.replace(key, "YOUR_KEY_HERE")}')

        try:
            with urlopen(url, timeout=10) as response:
                status, body = response.status, json.load(response)
        except HTTPError as error:
            status, body = error.code, json.loads(error.read() or b'{}')

        self.stdout.write(f'Status: {status}')
        holidays = body.get('response', {}).get('holidays') if isinstance(body.get('response'), dict) else None
        if holidays is None:
            self.stdout.write(json.dumps(body, indent=2).replace(key, 'YOUR_KEY_HERE'))
            return
        self.stdout.write(f'{len(holidays)} holidays')
        for holiday in holidays:
            self.stdout.write(f"{holiday['date']['iso'][:10]}  {holiday['name']}  ({holiday['primary_type']})")
